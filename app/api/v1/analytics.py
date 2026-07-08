"""数据分析接口 - 仪表盘数据（仅管理员可访问）"""
from datetime import date, timedelta

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_admin
from app.core.database import get_db
from app.models.user import User
from app.schemas.analytics import (
    UploadTrend,
    HotResource,
    UserActivity,
    StorageSummary,
)
from app.services.analytics_service import (
    get_upload_trends,
    get_hot_resources,
    get_user_activity,
    get_storage_summary,
)

router = APIRouter(prefix="/analytics", tags=["Analytics"])


@router.get("/upload-trends", response_model=list[UploadTrend])
async def upload_trends(
    start_date: str = Query(None, description="开始日期 YYYY-MM-DD，默认 30 天前"),
    end_date: str = Query(None, description="结束日期 YYYY-MM-DD，默认今天"),
    granularity: str = Query("day", pattern="^(day|week|month)$"),
    current_user: User = Depends(get_current_admin),
    db: AsyncSession = Depends(get_db),
):
    """上传趋势：按天/周/月聚合"""
    today = date.today()
    end = date.fromisoformat(end_date) if end_date else today
    start = date.fromisoformat(start_date) if start_date else end - timedelta(days=30)

    return await get_upload_trends(db, start, end, granularity)


@router.get("/hot-resources", response_model=list[HotResource])
async def hot_resources(
    top_n: int = Query(default=10, ge=1, le=50),
    start_date: str = Query(None),
    end_date: str = Query(None),
    current_user: User = Depends(get_current_admin),
    db: AsyncSession = Depends(get_db),
):
    """资源热度排名 TOP-N"""
    start = date.fromisoformat(start_date) if start_date else None
    end = date.fromisoformat(end_date) if end_date else None

    return await get_hot_resources(db, top_n, start, end)


@router.get("/user-activity", response_model=list[UserActivity])
async def user_activity(
    top_n: int = Query(default=10, ge=1, le=50),
    start_date: str = Query(None),
    end_date: str = Query(None),
    current_user: User = Depends(get_current_admin),
    db: AsyncSession = Depends(get_db),
):
    """用户活跃度排名 TOP-N"""
    start = date.fromisoformat(start_date) if start_date else None
    end = date.fromisoformat(end_date) if end_date else None

    return await get_user_activity(db, top_n, start, end)


@router.get("/storage-summary", response_model=StorageSummary)
async def storage_summary(
    current_user: User = Depends(get_current_admin),
    db: AsyncSession = Depends(get_db),
):
    """存储空间使用概况"""
    return await get_storage_summary(db)
