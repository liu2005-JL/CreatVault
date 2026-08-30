"""认证业务逻辑"""
from datetime import timedelta

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.security import (
    hash_password,
    verify_password,
    create_access_token,
    create_refresh_token,
    decode_token,
)
from app.models.user import User
from app.models.role import Role
from app.schemas.auth import RegisterRequest, LoginRequest, TokenResponse
from app.utils.redis_client import add_token_to_blacklist


async def register_user(db: AsyncSession, req: RegisterRequest) -> User:
    """用户注册"""
    # 检查用户名/邮箱是否已存在
    existing = await db.execute(
        select(User).where((User.username == req.username) | (User.email == req.email))
    )
    if existing.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Username or email already registered",
        )

    # 默认 member 角色（按名称查找，避免硬编码 ID）
    role_result = await db.execute(select(Role).where(Role.name == "member"))
    role = role_result.scalar_one_or_none()
    if role is None:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Member role is not initialized",
        )

    user = User(
        username=req.username,
        email=req.email,
        hashed_password=hash_password(req.password),
        nickname=req.nickname,
        role_id=role.id,
    )
    db.add(user)
    await db.flush()
    return user


async def login_user(db: AsyncSession, req: LoginRequest) -> TokenResponse:
    """用户登录"""
    # 支持用户名或邮箱登录
    result = await db.execute(
        select(User).where(
            (User.username == req.login) | (User.email == req.login)
        )
    )
    user = result.scalar_one_or_none()

    if user is None or not verify_password(req.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid credentials",
        )

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Account is disabled",
        )

    token_data = {"sub": str(user.id), "username": user.username}
    access_token = create_access_token(token_data)
    refresh_token = create_refresh_token(token_data)

    return TokenResponse(
        access_token=access_token,
        refresh_token=refresh_token,
    )


async def refresh_access_token(refresh_token_str: str) -> TokenResponse:
    """刷新令牌"""
    payload = decode_token(refresh_token_str)
    if payload is None or payload.get("type") != "refresh":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid refresh token",
        )

    # 检查是否在黑名单
    from app.utils.redis_client import is_token_blacklisted
    if await is_token_blacklisted(refresh_token_str):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token has been revoked",
        )

    user_id = payload.get("sub")
    username = payload.get("username")
    token_data = {"sub": user_id, "username": username}

    access_token = create_access_token(token_data)
    new_refresh_token = create_refresh_token(token_data)

    # 旧 refresh token 加入黑名单
    expire_seconds = settings.REFRESH_TOKEN_EXPIRE_DAYS * 24 * 3600
    await add_token_to_blacklist(refresh_token_str, expire_seconds)

    return TokenResponse(
        access_token=access_token,
        refresh_token=new_refresh_token,
    )


async def logout_user(access_token: str) -> None:
    """登出：将 access token 加入黑名单"""
    payload = decode_token(access_token)
    if payload:
        expire_at = payload.get("exp", 0)
        from datetime import datetime, timezone
        now = datetime.now(timezone.utc).timestamp()
        remaining = max(0, int(expire_at - now))
        await add_token_to_blacklist(access_token, remaining)
