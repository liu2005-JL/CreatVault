"""认证业务逻辑"""
from datetime import datetime, timedelta, timezone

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
from app.utils.redis_client import add_token_to_blacklist, get_redis, is_token_blacklisted

# 登录限流：15 分钟内最多 5 次失败
LOGIN_MAX_ATTEMPTS = 5
LOGIN_WINDOW_SECONDS = 15 * 60


def _login_failure_key(login: str) -> str:
    return f"login:fail:{login.lower()}"


async def register_user(db: AsyncSession, req: RegisterRequest) -> User:
    """用户注册"""
    # 检查注册开关
    from app.services.settings_service import get_allow_registration

    if not await get_allow_registration(db):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Registration is disabled by the administrator",
        )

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
    """用户登录（带失败限流，Redis 不可用时降级为不限流）"""
    key = _login_failure_key(req.login)
    try:
        r = await get_redis()
        fails = int(await r.get(key) or 0)
        if fails >= LOGIN_MAX_ATTEMPTS:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="Too many failed login attempts, please try again later",
            )
    except HTTPException:
        raise
    except Exception:
        r = None  # Redis 不可用 → 跳过限流

    # 支持用户名或邮箱登录
    result = await db.execute(
        select(User).where(
            (User.username == req.login) | (User.email == req.login)
        )
    )
    user = result.scalar_one_or_none()

    if user is None or not verify_password(req.password, user.hashed_password):
        if r is not None:
            try:
                pipe = r.pipeline()
                pipe.incr(key)
                pipe.expire(key, LOGIN_WINDOW_SECONDS)
                await pipe.execute()
            except Exception:
                pass
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid credentials",
        )

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Account is disabled",
        )

    # 登录成功：清空失败计数
    if r is not None:
        try:
            await r.delete(key)
        except Exception:
            pass

    token_data = {"sub": str(user.id), "username": user.username}
    access_token = create_access_token(token_data)
    refresh_token = create_refresh_token(token_data)

    return TokenResponse(
        access_token=access_token,
        refresh_token=refresh_token,
    )


async def refresh_access_token(db: AsyncSession, refresh_token_str: str) -> TokenResponse:
    """刷新令牌：校验 token 类型/黑名单/用户仍存在且启用"""
    payload = decode_token(refresh_token_str)
    if payload is None or payload.get("type") != "refresh":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid refresh token",
        )

    # 检查是否在黑名单
    if await is_token_blacklisted(refresh_token_str):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token has been revoked",
        )

    user_id = payload.get("sub")
    if user_id is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token payload",
        )
    try:
        user_id_int = int(user_id)
    except (TypeError, ValueError):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token payload",
        )

    # 校验用户仍存在且启用
    result = await db.execute(select(User).where(User.id == user_id_int))
    user = result.scalar_one_or_none()
    if user is None or not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User no longer exists or is disabled",
        )

    token_data = {"sub": str(user.id), "username": user.username}

    access_token = create_access_token(token_data)
    new_refresh_token = create_refresh_token(token_data)

    # 旧 refresh token 加入黑名单
    expire_seconds = settings.REFRESH_TOKEN_EXPIRE_DAYS * 24 * 3600
    await add_token_to_blacklist(refresh_token_str, expire_seconds)

    return TokenResponse(
        access_token=access_token,
        refresh_token=new_refresh_token,
    )


async def logout_user(access_token: str, refresh_token: str | None = None) -> None:
    """登出：将 access token（及可选的 refresh token）加入黑名单"""
    for token in (access_token, refresh_token):
        if not token:
            continue
        payload = decode_token(token)
        if not payload:
            continue
        expire_at = payload.get("exp", 0)
        now = datetime.now(timezone.utc).timestamp()
        remaining = max(0, int(expire_at - now))
        if remaining > 0:
            await add_token_to_blacklist(token, remaining)
