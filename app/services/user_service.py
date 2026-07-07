"""用户管理业务逻辑"""
from typing import Optional

from fastapi import HTTPException, status
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.user import User
from app.models.role import Role
from app.schemas.user import UserUpdateRequest


async def get_user_by_id(db: AsyncSession, user_id: int) -> User:
    """根据 ID 获取用户（包含角色）"""
    result = await db.execute(
        select(User).options(selectinload(User.role)).where(User.id == user_id)
    )
    user = result.scalar_one_or_none()
    if user is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    return user


async def get_users_list(
    db: AsyncSession,
    page: int = 1,
    page_size: int = 20,
    is_active: Optional[bool] = None,
) -> tuple[list[User], int]:
    """获取用户列表（分页）"""
    query = select(User).options(selectinload(User.role))

    if is_active is not None:
        query = query.where(User.is_active == is_active)

    count_query = select(func.count()).select_from(User)
    if is_active is not None:
        count_query = count_query.where(User.is_active == is_active)

    total = (await db.execute(count_query)).scalar() or 0
    offset = (page - 1) * page_size
    result = await db.execute(query.offset(offset).limit(page_size))
    users = list(result.scalars().all())
    return users, total


async def update_current_user(
    db: AsyncSession, user: User, req: UserUpdateRequest
) -> User:
    """更新当前用户资料"""
    if req.nickname is not None:
        user.nickname = req.nickname
    if req.avatar_url is not None:
        user.avatar_url = req.avatar_url
    if req.email is not None:
        # 检查邮箱唯一性
        existing = await db.execute(
            select(User).where(User.email == req.email, User.id != user.id)
        )
        if existing.scalar_one_or_none():
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Email already in use",
            )
        user.email = req.email
    await db.flush()
    return user


async def update_user_role(
    db: AsyncSession, user_id: int, role_id: int
) -> User:
    """修改用户角色"""
    user = await get_user_by_id(db, user_id)

    role_result = await db.execute(select(Role).where(Role.id == role_id))
    role = role_result.scalar_one_or_none()
    if role is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Role not found")

    user.role_id = role.id
    await db.flush()
    return await get_user_by_id(db, user_id)


async def disable_user(db: AsyncSession, user_id: int) -> None:
    """禁用用户（软删除）"""
    user = await get_user_by_id(db, user_id)
    user.is_active = False
    await db.flush()
