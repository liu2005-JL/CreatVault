"""数据分析 Schema"""
from datetime import date
from pydantic import BaseModel


class TrendsQuery(BaseModel):
    start_date: date
    end_date: date
    granularity: str = "day"  # day / week / month


class UploadTrend(BaseModel):
    date: str
    count: int
    total_size: int


class HotResource(BaseModel):
    resource_id: int
    original_name: str
    mime_type: str
    views: int
    downloads: int
    comments: int


class UserActivity(BaseModel):
    user_id: int
    username: str
    uploads: int
    comments: int
    last_active: str


class StorageSummary(BaseModel):
    total_used: int
    quota: int
    resource_count: int
    by_type: dict[str, int]
