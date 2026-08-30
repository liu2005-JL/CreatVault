"""系统管理接口 - 操作日志、回收站、系统设置"""
import os
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import delete, select, func
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.api.deps import get_current_admin
from app.core.database import get_db
from app.models.user import User
from app.models.resource import Resource
from app.models.activity_log import ActivityLog
from app.schemas.common import PaginatedResponse, MessageResponse
from app.schemas.admin import SettingsUpdateRequest
from app.models.comment import Comment
from app.services.settings_service import set_setting

router = APIRouter(prefix="/admin", tags=["Admin"])


# ─── 操作日志 ────────────────────────────────────────────────────

@router.get("/logs", response_model=PaginatedResponse[dict])
async def get_logs(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    action: str | None = Query(None),
    user_id: int | None = Query(None),
    resource_id: int | None = Query(None),
    current_user: User = Depends(get_current_admin),
    db: AsyncSession = Depends(get_db),
):
    """操作日志查询（管理员）"""
    query = select(ActivityLog).options(selectinload(ActivityLog.user))

    if action:
        query = query.where(ActivityLog.action.ilike(f"%{action}%"))
    if user_id is not None:
        query = query.where(ActivityLog.user_id == user_id)
    if resource_id is not None:
        query = query.where(ActivityLog.resource_id == resource_id)

    # 计数
    count_query = select(func.count()).select_from(ActivityLog)
    if action:
        count_query = count_query.where(ActivityLog.action.ilike(f"%{action}%"))
    if user_id is not None:
        count_query = count_query.where(ActivityLog.user_id == user_id)
    if resource_id is not None:
        count_query = count_query.where(ActivityLog.resource_id == resource_id)

    total = (await db.execute(count_query)).scalar() or 0
    total_pages = max(1, (total + page_size - 1) // page_size)

    offset = (page - 1) * page_size
    result = await db.execute(
        query.order_by(ActivityLog.created_at.desc()).offset(offset).limit(page_size)
    )
    logs = result.scalars().all()

    return PaginatedResponse(
        items=[
            {
                "id": log.id,
                "user_id": log.user_id,
                "username": log.user.username if log.user else None,
                "action": log.action,
                "resource_id": log.resource_id,
                "details": log.details,
                "ip_address": log.ip_address,
                "created_at": str(log.created_at),
            }
            for log in logs
        ],
        total=total,
        page=page,
        page_size=page_size,
        total_pages=total_pages,
    )


# ─── 回收站 ──────────────────────────────────────────────────────

@router.get("/recycle-bin", response_model=PaginatedResponse[dict])
async def recycle_bin(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    current_user: User = Depends(get_current_admin),
    db: AsyncSession = Depends(get_db),
):
    """回收站资源列表"""
    query = (
        select(Resource)
        .options(selectinload(Resource.uploader), selectinload(Resource.tags))
        .where(Resource.deleted_at.isnot(None))
    )
    count_query = (
        select(func.count()).select_from(Resource).where(Resource.deleted_at.isnot(None))
    )

    total = (await db.execute(count_query)).scalar() or 0
    total_pages = max(1, (total + page_size - 1) // page_size)

    offset = (page - 1) * page_size
    result = await db.execute(
        query.order_by(Resource.deleted_at.desc()).offset(offset).limit(page_size)
    )
    items = result.scalars().all()

    return PaginatedResponse(
        items=[
            {
                "id": r.id,
                "original_name": r.original_name,
                "mime_type": r.mime_type,
                "size": r.size,
                "uploader_name": r.uploader.username if r.uploader else None,
                "deleted_at": str(r.deleted_at),
                "tags": [t.name for t in r.tags] if r.tags else [],
            }
            for r in items
        ],
        total=total,
        page=page,
        page_size=page_size,
        total_pages=total_pages,
    )


@router.post("/recycle-bin/{res_id}/restore", response_model=MessageResponse)
async def restore_resource(
    res_id: int,
    current_user: User = Depends(get_current_admin),
    db: AsyncSession = Depends(get_db),
):
    """从回收站恢复资源"""
    result = await db.execute(
        select(Resource).where(Resource.id == res_id, Resource.deleted_at.isnot(None))
    )
    resource = result.scalar_one_or_none()
    if resource is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Resource not in recycle bin")

    resource.deleted_at = None
    await db.flush()
    return MessageResponse(message="Resource restored")


@router.delete("/recycle-bin/{res_id}/permanent", response_model=MessageResponse)
async def permanent_delete(
    res_id: int,
    current_user: User = Depends(get_current_admin),
    db: AsyncSession = Depends(get_db),
):
    """彻底删除资源（先删 DB 记录并回收配额，再删物理文件）"""
    result = await db.execute(
        select(Resource)
        .options(selectinload(Resource.uploader))
        .where(Resource.id == res_id, Resource.deleted_at.isnot(None))
    )
    resource = result.scalar_one_or_none()
    if resource is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Resource not in recycle bin")

    # 删除关联评论（明确删除，而非依赖外键级联）
    await db.execute(delete(Comment).where(Comment.resource_id == resource.id))

    # 回收用户配额
    if resource.uploader is not None:
        resource.uploader.storage_used = max(0, resource.uploader.storage_used - resource.size)

    file_path = resource.file_path

    # 先删 DB 行：DB 失败时物理文件不丢
    await db.delete(resource)
    await db.flush()

    # 再删除物理文件
    try:
        if file_path and os.path.exists(file_path):
            os.remove(file_path)
    except Exception:
        pass

    return MessageResponse(message="Resource permanently deleted")


# ─── 系统设置 ────────────────────────────────────────────────────

@router.put("/settings", response_model=MessageResponse)
async def update_settings(
    req: SettingsUpdateRequest,
    current_user: User = Depends(get_current_admin),
    db: AsyncSession = Depends(get_db),
):
    """更新系统设置（持久化到 system_settings 表）"""
    updated = []

    if req.storage_quota_mb is not None:
        await set_setting(db, "storage_quota_mb", req.storage_quota_mb)
        updated.append(f"storage_quota_mb={req.storage_quota_mb}")

    if req.allow_registration is not None:
        await set_setting(db, "allow_registration", req.allow_registration)
        updated.append(f"allow_registration={req.allow_registration}")

    await db.flush()
    return MessageResponse(
        message="Settings updated",
        detail=", ".join(updated) if updated else "No changes",
    )
