"""资源管理业务逻辑 - 上传/CRUD/下载/评论"""
from datetime import datetime, timezone
from pathlib import Path
from typing import BinaryIO, Optional

from fastapi import HTTPException, UploadFile, status
from sqlalchemy import select, func, or_
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.config import settings
from app.models.resource import Resource
from app.models.tag import Tag
from app.models.comment import Comment
from app.models.user import User
from app.models.activity_log import ActivityLog
from app.services.file_storage import file_storage
from app.services.settings_service import get_storage_quota_mb
from app.utils.file_utils import generate_filename, detect_mime_type
from app.utils.redis_client import get_redis
from app.schemas.comment import CommentCreate
from app.schemas.resource import ResourceUpdateRequest


async def upload_single(
    db: AsyncSession,
    file: UploadFile,
    uploader: User,
    title: Optional[str] = None,
    description: Optional[str] = None,
    category_id: Optional[int] = None,
    project_id: Optional[int] = None,
    tags: list[str] | None = None,
    is_public: bool = False,
) -> Resource:
    """上传单个文件

    - MIME 类型以扩展名检测为准（不信任客户端 Content-Type）
    - 分块流式写入临时文件，支持 MAX_UPLOAD_SIZE_MB 上限
    - 配额从 system_settings 动态读取
    """
    import os
    import tempfile
    from io import BytesIO

    if tags is None:
        tags = []

    # 权威 MIME：以扩展名检测为准，忽略客户端伪造的 content_type
    mime_type = detect_mime_type(file.filename or "")
    if mime_type not in settings.ALLOWED_MIME_TYPES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported file type: {mime_type}",
        )

    # 生成唯一文件名
    stored_name = generate_filename(file.filename or "unknown")

    max_bytes = (
        settings.MAX_UPLOAD_SIZE_MB * 1024 * 1024
        if settings.MAX_UPLOAD_SIZE_MB and settings.MAX_UPLOAD_SIZE_MB > 0
        else None
    )

    # 流式写入临时文件，同时统计大小并校验上限（避免全量读入内存）
    tmp_path = None
    file_size = 0
    try:
        with tempfile.NamedTemporaryFile(delete=False, suffix=stored_name) as tmp:
            tmp_path = tmp.name
            while True:
                chunk = await file.read(1024 * 1024)  # 1MB chunks
                if not chunk:
                    break
                file_size += len(chunk)
                if max_bytes is not None and file_size > max_bytes:
                    raise HTTPException(
                        status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                        detail=f"File exceeds maximum upload size of {settings.MAX_UPLOAD_SIZE_MB} MB",
                    )
                tmp.write(chunk)

        # 检查配额（动态读取）
        quota_mb = await get_storage_quota_mb(db)
        if uploader.storage_used + file_size > quota_mb * 1024 * 1024:
            raise HTTPException(
                status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                detail="Storage quota exceeded",
            )

        # 保存到存储
        with open(tmp_path, "rb") as f:
            filepath = await file_storage.save(f, stored_name)

        # 解析图片尺寸（临时文件删除前读取）
        width, height = None, None
        if mime_type and mime_type.startswith("image/"):
            try:
                from PIL import Image
                with open(tmp_path, "rb") as f:
                    img = Image.open(f)
                    width, height = img.size
            except Exception:
                pass
    finally:
        if tmp_path and os.path.exists(tmp_path):
            os.remove(tmp_path)

    # 创建资源记录
    resource = Resource(
        filename=stored_name,
        original_name=file.filename or stored_name,
        file_path=filepath,
        mime_type=mime_type,
        size=file_size,
        width=width,
        height=height,
        title=title or file.filename,
        description=description,
        uploader_id=uploader.id,
        category_id=category_id,
        project_id=project_id,
        is_public=is_public,
    )

    db.add(resource)
    await db.flush()

    # 处理标签关联
    if tags:
        await _set_resource_tags(db, resource, tags)

    # 更新用户已用空间
    uploader.storage_used += file_size

    # 记录日志
    await _log_activity(db, uploader.id, "resource:upload", resource.id, f"Uploaded {stored_name}")

    await db.flush()

    # 重新查询以加载关联关系（避免 MissingGreenlet）
    result = await db.execute(
        select(Resource)
        .options(
            selectinload(Resource.tags),
            selectinload(Resource.uploader),
        )
        .where(Resource.id == resource.id)
    )
    return result.scalar_one()


async def upload_batch(
    db: AsyncSession,
    files: list[UploadFile],
    uploader: User,
    title: Optional[str] = None,
    description: Optional[str] = None,
    category_id: Optional[int] = None,
    project_id: Optional[int] = None,
    tags: list[str] | None = None,
    is_public: bool = False,
) -> list[Resource]:
    """批量上传文件（元数据应用于每个文件）"""
    results = []
    for file in files:
        resource = await upload_single(
            db, file, uploader,
            title=title, description=description,
            category_id=category_id, project_id=project_id,
            tags=tags, is_public=is_public,
        )
        results.append(resource)
    return results


def _can_view(resource: Resource, user: User) -> bool:
    """能否查看/下载资源：公开、上传者本人或管理员"""
    if resource.is_public:
        return True
    if user.id == resource.uploader_id:
        return True
    if user.role is not None and user.role.name == "admin":
        return True
    return False


def _can_manage(resource: Resource, user: User) -> bool:
    """能否管理（修改/删除/分享）资源：上传者本人或管理员"""
    if user.id == resource.uploader_id:
        return True
    if user.role is not None and user.role.name == "admin":
        return True
    return False


async def get_resource_list(
    db: AsyncSession,
    page: int = 1,
    page_size: int = 20,
    mime_type: Optional[str] = None,
    category_id: Optional[int] = None,
    uploader_id: Optional[int] = None,
    sort_by: str = "created_at",
    order: str = "desc",
    is_public: Optional[bool] = None,
    current_user: Optional[User] = None,
) -> tuple[list[Resource], int]:
    """获取资源列表（分页、过滤、排序）

    非管理员只能看到公开资源 + 自己上传的资源。
    """
    # 可见性条件：公开 OR 自己的（管理员可见全部）
    visible_cond = or_(Resource.is_public == True, Resource.uploader_id == (current_user.id if current_user else -1))
    if current_user is not None and current_user.role is not None and current_user.role.name == "admin":
        visible_cond = Resource.deleted_at.is_(None)

    query = (
        select(Resource)
        .options(selectinload(Resource.tags), selectinload(Resource.uploader))
        .where(Resource.deleted_at.is_(None), visible_cond)
    )

    if mime_type:
        query = query.where(Resource.mime_type == mime_type)
    if category_id is not None:
        query = query.where(Resource.category_id == category_id)
    if uploader_id is not None:
        query = query.where(Resource.uploader_id == uploader_id)
    if is_public is not None:
        query = query.where(Resource.is_public == is_public)

    # 计数
    count_query = (
        select(func.count())
        .select_from(Resource)
        .where(Resource.deleted_at.is_(None), visible_cond)
    )
    if mime_type:
        count_query = count_query.where(Resource.mime_type == mime_type)
    if category_id is not None:
        count_query = count_query.where(Resource.category_id == category_id)
    if uploader_id is not None:
        count_query = count_query.where(Resource.uploader_id == uploader_id)
    if is_public is not None:
        count_query = count_query.where(Resource.is_public == is_public)

    total = (await db.execute(count_query)).scalar() or 0

    # 排序
    sort_col = getattr(Resource, sort_by, Resource.created_at)
    query = query.order_by(sort_col.asc() if order == "asc" else sort_col.desc())

    # 分页
    offset = (page - 1) * page_size
    result = await db.execute(query.offset(offset).limit(page_size))
    items = list(result.scalars().all())

    return items, total


async def get_resource_by_id(
    db: AsyncSession, resource_id: int, current_user: Optional[User] = None
) -> Resource:
    """根据 ID 获取资源详情（带可见性校验）"""
    result = await db.execute(
        select(Resource)
        .options(
            selectinload(Resource.tags),
            selectinload(Resource.uploader),
            selectinload(Resource.comments).selectinload(Comment.user),
            selectinload(Resource.category),
        )
        .where(Resource.id == resource_id, Resource.deleted_at.is_(None))
    )
    resource = result.scalar_one_or_none()
    if resource is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Resource not found")
    if current_user is not None and not _can_view(resource, current_user):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have permission to view this resource",
        )
    return resource


async def update_resource(
    db: AsyncSession,
    resource_id: int,
    req: ResourceUpdateRequest,
    updated_by: User,
) -> Resource:
    """更新资源元信息"""
    resource = await get_resource_by_id(db, resource_id, current_user=updated_by)

    # 权限检查：仅上传者或管理员可修改
    if not _can_manage(resource, updated_by):
        raise HTTPException(status_code=403, detail="You can only edit your own resources")

    if req.title is not None:
        resource.title = req.title
    if req.description is not None:
        resource.description = req.description
    if req.category_id is not None:
        resource.category_id = req.category_id
    if req.project_id is not None:
        resource.project_id = req.project_id
    if req.tags is not None:
        resource.tags.clear()
        await _set_resource_tags(db, resource, req.tags)
        # 重新加载标签（refresh 会从 DB 重新读取，避免响应返回旧的空集合）
        await db.refresh(resource, attribute_names=["tags"])
    if req.is_public is not None:
        resource.is_public = req.is_public

    # 清除缓存
    r = await get_redis()
    await r.delete(f"resource:{resource_id}")

    await _log_activity(db, updated_by.id, "resource:update", resource_id, "Updated metadata")
    await db.flush()
    return resource


async def soft_delete_resource(
    db: AsyncSession, resource_id: int, deleted_by: User
) -> None:
    """软删除资源（移入回收站）"""
    resource = await get_resource_by_id(db, resource_id, current_user=deleted_by)

    # 权限检查：仅上传者或管理员可删除
    if not _can_manage(resource, deleted_by):
        raise HTTPException(status_code=403, detail="You can only delete your own resources")

    resource.deleted_at = datetime.now(timezone.utc)

    # 回收配额
    if resource.uploader is not None:
        resource.uploader.storage_used = max(0, resource.uploader.storage_used - resource.size)

    await _log_activity(db, deleted_by.id, "resource:delete", resource_id, "Soft deleted")


async def get_download_url(
    resource: Resource,
    expires_in: int = 3600,
    base_url: Optional[str] = None,
    user_id: Optional[int] = None,
) -> str:
    """生成预签名下载链接

    - 使用请求的 base_url 而非硬编码 localhost
    - Redis 中记录 {path, resource_id, user_id}，供真实下载时记录日志
    """
    import json
    import secrets
    token = secrets.token_urlsafe(32)
    payload = json.dumps({
        "path": resource.file_path,
        "resource_id": resource.id,
        "user_id": user_id,
    })
    r = await get_redis()
    await r.setex(f"download:{token}", expires_in, payload)

    base = (base_url or "http://localhost:8000/").rstrip("/") + "/"
    return f"{base}api/v1/resources/download/{token}"


async def generate_share_link(
    db: AsyncSession,
    resource: Resource,
    expires_hours: int,
    owner: User,
    base_url: Optional[str] = None,
) -> str:
    """生成分享链接（仅资源可见者可分享），返回完整 URL"""
    if not _can_view(resource, owner):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have permission to share this resource",
        )
    import secrets
    token = secrets.token_urlsafe(32)
    expires_seconds = expires_hours * 3600
    r = await get_redis()
    await r.setex(f"share:{token}", expires_seconds, str(resource.id))

    await _log_activity(db, owner.id, "resource:share", resource.id, f"Share link created ({expires_hours}h)")
    base = (base_url or "http://localhost:8000/").rstrip("/") + "/"
    return f"{base}api/v1/resources/shared/{token}"


async def add_comment(
    db: AsyncSession,
    resource_id: int,
    user: User,
    req: CommentCreate,
) -> Comment:
    """给资源添加评论（仅可见者可评论）"""
    resource = await get_resource_by_id(db, resource_id, current_user=user)

    comment = Comment(
        resource_id=resource.id,
        user_id=user.id,
        content=req.content,
    )
    db.add(comment)
    await db.flush()

    await _log_activity(db, user.id, "comment:create", resource_id, "Added comment")

    # 清除缓存
    r = await get_redis()
    await r.delete(f"resource:{resource_id}")

    return comment


async def get_comments(
    db: AsyncSession,
    resource_id: int,
    page: int = 1,
    page_size: int = 20,
    user: Optional[User] = None,
) -> tuple[list[Comment], int]:
    """获取资源评论列表（仅可见者可查看）"""
    await get_resource_by_id(db, resource_id, current_user=user)

    count_result = await db.execute(
        select(func.count()).select_from(Comment).where(Comment.resource_id == resource_id)
    )
    total = count_result.scalar() or 0

    offset = (page - 1) * page_size
    result = await db.execute(
        select(Comment)
        .options(selectinload(Comment.user))
        .where(Comment.resource_id == resource_id)
        .order_by(Comment.created_at.desc())
        .offset(offset)
        .limit(page_size)
    )
    comments = list(result.scalars().all())
    return comments, total


async def _set_resource_tags(db: AsyncSession, resource: Resource, tag_names: list[str]) -> None:
    """设置资源标签关联"""
    for name in tag_names:
        name = name.strip().lower()
        if not name:
            continue
        result = await db.execute(select(Tag).where(Tag.name == name))
        tag = result.scalar_one_or_none()
        if tag is None:
            tag = Tag(name=name)
            db.add(tag)
            await db.flush()
        # 检查是否已关联（通过 resource_tags 表查询，避免 lazy-load resource.tags）
        from app.models.resource_tag import ResourceTag
        existing = await db.execute(
            select(ResourceTag).where(
                ResourceTag.resource_id == resource.id,
                ResourceTag.tag_id == tag.id,
            )
        )
        if existing.scalar_one_or_none() is None:
            db.add(ResourceTag(resource_id=resource.id, tag_id=tag.id))


async def _log_activity(
    db: AsyncSession | None,
    user_id: int | None,
    action: str,
    resource_id: int | None,
    details: str | None,
) -> None:
    """记录操作日志（IP 取自请求上下文）"""
    if db is None:
        return
    from app.core.context import request_ip

    log = ActivityLog(
        user_id=user_id,
        action=action,
        resource_id=resource_id,
        details=details,
        ip_address=request_ip.get(),
    )
    db.add(log)
