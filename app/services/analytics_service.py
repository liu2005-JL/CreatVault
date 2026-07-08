"""数据分析服务 - 上传趋势、热度排行、活跃度、存储概况"""
from datetime import date, datetime, timedelta
from collections import defaultdict

from sqlalchemy import select, func, extract, text, and_, case
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.config import settings
from app.models.resource import Resource
from app.models.comment import Comment
from app.models.activity_log import ActivityLog
from app.models.user import User
from app.schemas.analytics import (
    UploadTrend,
    HotResource,
    UserActivity,
    StorageSummary,
)


async def get_upload_trends(
    db: AsyncSession,
    start_date: date,
    end_date: date,
    granularity: str = "day",
) -> list[UploadTrend]:
    """获取上传趋势数据：按时间粒度聚合上传数量和总大小"""

    date_trunc = {
        "day": func.date_trunc("day", Resource.created_at),
        "week": func.date_trunc("week", Resource.created_at),
        "month": func.date_trunc("month", Resource.created_at),
    }.get(granularity, func.date_trunc("day", Resource.created_at))

    query = (
        select(
            date_trunc.label("period"),
            func.count(Resource.id).label("count"),
            func.coalesce(func.sum(Resource.size), 0).label("total_size"),
        )
        .where(
            Resource.created_at >= start_date,
            Resource.created_at < end_date + timedelta(days=1),
        )
        .group_by("period")
        .order_by("period")
    )

    result = await db.execute(query)
    rows = result.all()

    trends = [
        UploadTrend(
            date=str(row.period.date()),
            count=row.count or 0,
            total_size=row.total_size or 0,
        )
        for row in rows
    ]
    return trends


async def get_hot_resources(
    db: AsyncSession,
    top_n: int = 10,
    start_date: date | None = None,
    end_date: date | None = None,
) -> list[HotResource]:
    """获取资源热度排名：按下载/评论/分享综合计算"""

    conditions = [ActivityLog.resource_id.isnot(None)]
    if start_date:
        conditions.append(ActivityLog.created_at >= start_date)
    if end_date:
        conditions.append(ActivityLog.created_at < end_date + timedelta(days=1))

    # 统计每类操作次数
    stats_query = (
        select(
            ActivityLog.resource_id,
            func.count(
                case((ActivityLog.action.like("%download%"), 1))
            ).label("downloads"),
            func.count(
                case((ActivityLog.action.like("%comment%"), 1))
            ).label("comment_logs"),
            func.count(
                case((ActivityLog.action.like("%share%"), 1))
            ).label("share_logs"),
            func.count().label("total_events"),
        )
        .where(and_(*conditions))
        .group_by(ActivityLog.resource_id)
        .order_by(func.count().desc())
        .limit(top_n)
    )

    result = await db.execute(stats_query)
    rows = result.all()

    if not rows:
        return []

    resource_ids = [row.resource_id for row in rows]
    resources_result = await db.execute(
        select(Resource).where(
            Resource.id.in_(resource_ids),
            Resource.deleted_at.is_(None),
        )
    )
    resource_map = {r.id: r for r in resources_result.scalars().all()}

    hot_list = []
    for row in rows:
        r = resource_map.get(row.resource_id)
        if r is None:
            continue
        # 评论数取实际 comment 表计数
        comment_count_result = await db.execute(
            select(func.count()).select_from(Comment).where(Comment.resource_id == r.id)
        )
        comment_count = comment_count_result.scalar() or 0

        hot_list.append(HotResource(
            resource_id=r.id,
            original_name=r.original_name,
            mime_type=r.mime_type,
            views=row.total_events or 0,
            downloads=row.downloads or 0,
            comments=comment_count + (row.comment_logs or 0),
        ))

    return hot_list


async def get_user_activity(
    db: AsyncSession,
    top_n: int = 10,
    start_date: date | None = None,
    end_date: date | None = None,
) -> list[UserActivity]:
    """获取用户活跃度统计"""
    conditions = [ActivityLog.user_id.isnot(None)]
    if start_date:
        conditions.append(ActivityLog.created_at >= start_date)
    if end_date:
        conditions.append(ActivityLog.created_at < end_date + timedelta(days=1))

    query = (
        select(
            ActivityLog.user_id,
            User.username,
            func.count(
                case((ActivityLog.action.like("resource:upload%"), 1))
            ).label("uploads"),
            func.count(
                case((ActivityLog.action.like("%comment%"), 1))
            ).label("comments"),
            func.max(ActivityLog.created_at).label("last_active"),
        )
        .join(User, ActivityLog.user_id == User.id)
        .where(and_(*conditions))
        .group_by(ActivityLog.user_id, User.username)
        .order_by(func.count().desc())
        .limit(top_n)
    )

    result = await db.execute(query)
    rows = result.all()

    return [
        UserActivity(
            user_id=row.user_id,
            username=row.username,
            uploads=row.uploads or 0,
            comments=row.comments or 0,
            last_active=str(row.last_active) if row.last_active else "-",
        )
        for row in rows
    ]


async def get_storage_summary(db: AsyncSession) -> StorageSummary:
    """获取存储空间使用概况"""
    # 总量
    total_result = await db.execute(
        select(
            func.count(Resource.id),
            func.coalesce(func.sum(Resource.size), 0),
        ).where(Resource.deleted_at.is_(None))
    )
    row = total_result.one()
    resource_count, total_used = row[0] or 0, row[1] or 0

    # 按类型分布（用 split_part 提取 mime_type 的主类型）
    type_result = await db.execute(
        select(
            func.coalesce(
                func.nullif(func.split_part(Resource.mime_type, "/", 1), ""),
                "other"
            ).label("type_group"),
            func.count(Resource.id),
        )
        .where(Resource.deleted_at.is_(None))
        .group_by("type_group")
    )
    by_type = {row.type_group or "other": row.count for row in type_result.all()}

    quota = settings.DEFAULT_STORAGE_QUOTA_MB * 1024 * 1024

    return StorageSummary(
        total_used=total_used,
        quota=quota,
        resource_count=resource_count,
        by_type=by_type,
    )
