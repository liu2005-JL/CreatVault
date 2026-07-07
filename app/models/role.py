"""角色模型 - 定义 RBAC 角色与权限"""
from sqlalchemy import String
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base

# 默认权限映射
DEFAULT_PERMISSIONS = {
    "admin": {
        "resource:upload": True, "resource:list": True, "resource:read": True,
        "resource:update": True, "resource:delete": True, "resource:download": True,
        "category:create": True, "category:update": True, "category:delete": True,
        "tag:create": True, "tag:update": True, "tag:delete": True,
        "user:list": True, "user:read": True, "user:update_role": True, "user:delete": True,
        "analytics:view": True,
        "admin:logs": True, "admin:recycle": True, "admin:delete": True, "admin:settings": True,
    },
    "member": {
        "resource:upload": True, "resource:list": True, "resource:read": True,
        "resource:update": True, "resource:download": True,
        "category:create": True, "category:update": True,
        "tag:create": True, "tag:update": True,
        "analytics:view": True,
    },
    "viewer": {
        "resource:list": True, "resource:read": True, "resource:download": True,
        "analytics:view": True,
    },
}


class Role(Base):
    __tablename__ = "roles"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(32), unique=True, nullable=False)
    permissions: Mapped[dict] = mapped_column(JSONB, nullable=False, default=dict)

    users: Mapped[list["User"]] = relationship("User", back_populates="role", lazy="selectin")
