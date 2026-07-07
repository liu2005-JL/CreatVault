"""资源相关 Schema"""
from datetime import datetime
from pydantic import BaseModel, Field


class ResourceCreateRequest(BaseModel):
    """上传/创建资源的元信息（可选）"""
    title: str | None = Field(None, max_length=256)
    description: str | None = None
    category_id: int | None = None
    project_id: int | None = None
    tags: list[str] = []
    is_public: bool = False


class ResourceUpdateRequest(BaseModel):
    title: str | None = Field(None, max_length=256)
    description: str | None = None
    category_id: int | None = None
    project_id: int | None = None
    tags: list[str] | None = None
    is_public: bool | None = None


class ResourceOut(BaseModel):
    id: int
    filename: str
    original_name: str
    mime_type: str
    size: int
    width: int | None
    height: int | None
    duration: float | None
    title: str | None
    description: str | None
    uploader_id: int
    uploader_name: str | None = None
    category_id: int | None
    project_id: int | None
    is_public: bool
    tags: list[str] = []
    comment_count: int = 0
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class ResourceListOut(BaseModel):
    id: int
    filename: str
    original_name: str
    mime_type: str
    size: int
    title: str | None
    uploader_name: str | None = None
    category_id: int | None
    tags: list[str] = []
    created_at: datetime

    model_config = {"from_attributes": True}


class DownloadUrlResponse(BaseModel):
    download_url: str
    expires_in: int


class ShareLinkRequest(BaseModel):
    expires_in_hours: int = Field(default=24, ge=1, le=720)
