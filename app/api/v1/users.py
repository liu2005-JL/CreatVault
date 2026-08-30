"""用户管理接口"""
from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user, get_current_admin
from app.core.database import get_db
from app.models.user import User
from app.schemas.user import (
    UserOut,
    UserUpdateRequest,
    UserRoleUpdateRequest,
    UserListResponse,
)
from app.schemas.common import PaginatedResponse, MessageResponse
from app.services.user_service import (
    get_user_by_id,
    get_users_list,
    update_current_user,
    update_user_role,
    disable_user,
)

router = APIRouter(prefix="/users", tags=["Users"])


@router.get("/me", response_model=UserOut)
async def read_current_user(current_user: User = Depends(get_current_user)):
    """获取当前用户信息"""
    return _user_to_out(current_user)


@router.put("/me", response_model=UserOut)
async def update_me(
    req: UserUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """更新个人资料"""
    user = await update_current_user(db, current_user, req)
    await db.refresh(user)
    return _user_to_out(user)


@router.get("", response_model=PaginatedResponse[UserListResponse])
async def list_users(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    is_active: bool | None = None,
    current_user: User = Depends(get_current_admin),
    db: AsyncSession = Depends(get_db),
):
    """用户列表（管理员）"""
    users, total = await get_users_list(db, page, page_size, is_active)
    total_pages = (total + page_size - 1) // page_size
    items = [
        UserListResponse(
            id=u.id,
            username=u.username,
            email=u.email,
            nickname=u.nickname,
            role_name=u.role.name if u.role else None,
            is_active=u.is_active,
            created_at=u.created_at,
        )
        for u in users
    ]
    return PaginatedResponse(
        items=items, total=total, page=page, page_size=page_size, total_pages=total_pages
    )


@router.get("/{user_id}", response_model=UserOut)
async def read_user(
    user_id: int,
    current_user: User = Depends(get_current_admin),
    db: AsyncSession = Depends(get_db),
):
    """用户详情"""
    user = await get_user_by_id(db, user_id)
    return _user_to_out(user)


@router.put("/{user_id}/role", response_model=MessageResponse)
async def change_user_role(
    user_id: int,
    req: UserRoleUpdateRequest,
    current_user: User = Depends(get_current_admin),
    db: AsyncSession = Depends(get_db),
):
    """修改用户角色"""
    await update_user_role(db, user_id, req.role_id, current_user)
    return MessageResponse(message="Role updated successfully")


@router.delete("/{user_id}", response_model=MessageResponse)
async def delete_user(
    user_id: int,
    current_user: User = Depends(get_current_admin),
    db: AsyncSession = Depends(get_db),
):
    """禁用用户"""
    await disable_user(db, user_id, current_user)
    return MessageResponse(message="User disabled successfully")


def _user_to_out(user: User) -> UserOut:
    """转换 User 模型为 UserOut 响应"""
    return UserOut(
        id=user.id,
        username=user.username,
        email=user.email,
        nickname=user.nickname,
        avatar_url=user.avatar_url,
        role_id=user.role_id,
        role_name=user.role.name if user.role else None,
        is_active=user.is_active,
        storage_used=user.storage_used,
        created_at=user.created_at,
    )
