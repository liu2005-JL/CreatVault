"""搜索 Schema"""
from datetime import datetime, date
from pydantic import BaseModel, Field
from typing import Optional


class SearchParams(BaseModel):
    """高级搜索参数"""
    q: str | None = Field(None, description="全文搜索关键词")
    tags: list[str] | None = None
    category_id: int | None = None
    mime_type: str | None = None
    uploader_id: int | None = None
    date_from: date | None = None
    date_to: date | None = None
    size_min: int | None = None
    size_max: int | None = None
    sort_by: str = Field("created_at", description="排序字段")
    order: str = Field("desc", description="asc / desc")
    page: int = 1
    page_size: int = 20
