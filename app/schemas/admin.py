"""系统管理 Schema"""
from pydantic import BaseModel, Field


class SettingsUpdateRequest(BaseModel):
    storage_quota_mb: int | None = Field(None, ge=100, description="存储配额 (MB)")
    allow_registration: bool | None = Field(None, description="是否开放注册")
