"""分类 Schema"""
from datetime import datetime
from pydantic import BaseModel, Field


class CategoryCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=128)
    parent_id: int | None = None


class CategoryUpdate(BaseModel):
    name: str = Field(..., min_length=1, max_length=128)


class CategoryOut(BaseModel):
    id: int
    name: str
    parent_id: int | None
    created_at: datetime
    children: list["CategoryOut"] = []

    model_config = {"from_attributes": True}
