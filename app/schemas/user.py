"""用户相关 Schema"""
from datetime import datetime
from pydantic import BaseModel, EmailStr, Field


class UserOut(BaseModel):
    id: int
    username: str
    email: str
    nickname: str | None
    avatar_url: str | None
    role_id: int
    role_name: str | None = None
    is_active: bool
    storage_used: int
    created_at: datetime

    model_config = {"from_attributes": True}


class UserUpdateRequest(BaseModel):
    nickname: str | None = Field(None, max_length=64)
    avatar_url: str | None = Field(None, max_length=512)
    email: EmailStr | None = None


class UserRoleUpdateRequest(BaseModel):
    role_id: int


class UserListResponse(BaseModel):
    id: int
    username: str
    email: str
    nickname: str | None
    role_name: str | None
    is_active: bool
    created_at: datetime

    model_config = {"from_attributes": True}
