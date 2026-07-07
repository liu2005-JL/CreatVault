"""评论 Schema"""
from datetime import datetime
from pydantic import BaseModel, Field


class CommentCreate(BaseModel):
    content: str = Field(..., min_length=1, max_length=2000)


class CommentOut(BaseModel):
    id: int
    resource_id: int
    user_id: int | None
    username: str | None = None
    content: str
    created_at: datetime

    model_config = {"from_attributes": True}
