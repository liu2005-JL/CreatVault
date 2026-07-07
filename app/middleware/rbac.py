"""RBAC 中间件 - FastAPI 依赖注入式权限控制"""
from typing import List, Optional

from fastapi import Depends, HTTPException, status

from app.api.deps import get_current_user
from app.models.user import User


class RBACMiddleware:
    """RBAC 权限中间件类，提供 Depends 兼容的权限检查"""

    @staticmethod
    async def require_permission(permission: str):
        """检查当前用户是否拥有指定权限"""

        async def check(user: User = Depends(get_current_user)) -> User:
            if user.role is None:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="No role assigned",
                )
            perms = user.role.permissions or {}
            if not perms.get(permission, False):
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail=f"Missing permission: {permission}",
                )
            return user

        return check

    @staticmethod
    async def require_admin(user: User = Depends(get_current_user)) -> User:
        """要求 admin 角色"""
        if user.role is None or user.role.name != "admin":
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Admin access required",
            )
        return user
