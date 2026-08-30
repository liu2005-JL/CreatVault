"""认证接口"""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.schemas.auth import (
    RegisterRequest,
    LoginRequest,
    TokenResponse,
    RefreshTokenRequest,
    LogoutRequest,
)
from app.schemas.common import MessageResponse
from app.services.auth_service import (
    register_user,
    login_user,
    refresh_access_token,
    logout_user,
)

router = APIRouter(prefix="/auth", tags=["Auth"])


@router.post("/register", status_code=status.HTTP_201_CREATED)
async def register(req: RegisterRequest, db: AsyncSession = Depends(get_db)):
    """用户注册"""
    user = await register_user(db, req)
    return MessageResponse(message="Registration successful", detail=f"User {user.username} created")


@router.post("/login", response_model=TokenResponse)
async def login(req: LoginRequest, db: AsyncSession = Depends(get_db)):
    """登录获取 JWT"""
    return await login_user(db, req)


@router.post("/refresh", response_model=TokenResponse)
async def refresh(req: RefreshTokenRequest, db: AsyncSession = Depends(get_db)):
    """刷新令牌"""
    return await refresh_access_token(db, req.refresh_token)


@router.post("/logout")
async def logout(req: LogoutRequest):
    """登出（同时吊销 access 与 refresh token）"""
    await logout_user(req.token, req.refresh_token)
    return MessageResponse(message="Logged out successfully")
