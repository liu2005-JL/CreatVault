"""资源管理接口"""
import mimetypes
import os
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Request, UploadFile, File, Form, status
from fastapi.responses import FileResponse, StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user, get_current_admin
from app.core.config import settings
from app.core.database import get_db
from app.models.user import User
from app.schemas.resource import (
    ResourceOut,
    ResourceListOut,
    ResourceUpdateRequest,
    ShareLinkRequest,
)
from app.schemas.common import PaginatedResponse, MessageResponse
from app.schemas.comment import CommentCreate, CommentOut
from app.services.resource_service import (
    upload_single,
    upload_batch,
    get_resource_list,
    get_resource_by_id,
    update_resource,
    soft_delete_resource,
    get_download_url,
    generate_share_link,
    add_comment,
    get_comments,
)
from app.utils.redis_client import get_redis

router = APIRouter(prefix="/resources", tags=["Resources"])


def _public_base_url(request: Request) -> str:
    """构造对浏览器可达的公开 base URL。

    优先使用反向代理传入的 X-Forwarded-* 头，否则退回请求自身的 base_url。
    """
    forwarded_host = request.headers.get("x-forwarded-host")
    if forwarded_host:
        scheme = request.headers.get("x-forwarded-proto") or request.url.scheme
        return f"{scheme}://{forwarded_host}/"
    return str(request.base_url)


# ─── 上传 ───────────────────────────────────────────────────────

@router.post("/upload", response_model=ResourceOut, status_code=status.HTTP_201_CREATED)
async def upload_file(
    file: UploadFile = File(...),
    title: str = Form(None),
    description: str = Form(None),
    category_id: int = Form(None),
    project_id: int = Form(None),
    tags: str = Form(""),
    is_public: bool = Form(False),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """上传单个文件"""
    tag_list = [t.strip() for t in tags.split(",") if t.strip()] if tags else []
    resource = await upload_single(
        db, file, current_user,
        title=title, description=description,
        category_id=category_id, project_id=project_id,
        tags=tag_list, is_public=is_public,
    )
    return _resource_to_out(resource)


@router.post("/upload/batch", response_model=list[ResourceOut], status_code=status.HTTP_201_CREATED)
async def batch_upload(
    files: list[UploadFile] = File(...),
    title: str = Form(None),
    description: str = Form(None),
    category_id: int = Form(None),
    project_id: int = Form(None),
    tags: str = Form(""),
    is_public: bool = Form(False),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """批量上传文件（元数据应用于批次内每个文件）"""
    tag_list = [t.strip() for t in tags.split(",") if t.strip()] if tags else []
    resources = await upload_batch(
        db, files, current_user,
        title=title, description=description,
        category_id=category_id, project_id=project_id,
        tags=tag_list, is_public=is_public,
    )
    return [_resource_to_out(r) for r in resources]


# ─── CRUD ────────────────────────────────────────────────────────

@router.get("", response_model=PaginatedResponse[ResourceListOut])
async def list_resources(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=settings.MAX_PAGE_SIZE),
    mime_type: str = Query(None),
    category_id: int = Query(None),
    uploader_id: int = Query(None),
    sort_by: str = Query("created_at"),
    order: str = Query("desc", pattern="^(asc|desc)$"),
    is_public: bool = Query(None),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """资源列表（分页、过滤、排序）"""
    items, total = await get_resource_list(
        db, page, page_size,
        mime_type=mime_type, category_id=category_id,
        uploader_id=uploader_id, sort_by=sort_by, order=order,
        is_public=is_public, current_user=current_user,
    )
    total_pages = max(1, (total + page_size - 1) // page_size)
    return PaginatedResponse(
        items=[_to_list_out(r) for r in items],
        total=total, page=page, page_size=page_size, total_pages=total_pages,
    )


@router.get("/{resource_id}", response_model=ResourceOut)
async def get_resource(
    resource_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """资源详情"""
    r = await get_resource_by_id(db, resource_id, current_user=current_user)
    return _resource_to_out(r)


@router.put("/{resource_id}", response_model=ResourceOut)
async def update_resource_meta(
    resource_id: int,
    req: ResourceUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """更新资源元信息"""
    r = await update_resource(db, resource_id, req, current_user)
    return _resource_to_out(r)


@router.delete("/{resource_id}", response_model=MessageResponse)
async def delete_resource(
    resource_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """软删除资源"""
    await soft_delete_resource(db, resource_id, current_user)
    return MessageResponse(message="Resource moved to recycle bin")


# ─── 下载 & 分享 ────────────────────────────────────────────────

@router.get("/{resource_id}/download")
async def download_resource(
    resource_id: int,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """获取下载链接（返回预签名 URL）"""
    resource = await get_resource_by_id(db, resource_id, current_user=current_user)
    url = await get_download_url(
        resource, base_url=_public_base_url(request), user_id=current_user.id
    )
    return {"download_url": url, "expires_in": 3600}


@router.get("/download/{token}")
async def serve_download(
    token: str,
    request: Request,
    db: AsyncSession = Depends(get_db),
):
    """实际文件下载（基于预签名 token），支持视频/音频流式播放"""
    import json

    from app.models.activity_log import ActivityLog

    r = await get_redis()
    raw = await r.get(f"download:{token}")
    if raw is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Invalid or expired download link")

    # 兼容旧格式（纯路径字符串）
    try:
        data = json.loads(raw)
        file_path = data["path"]
        resource_id = data.get("resource_id")
        downloader_id = data.get("user_id")
    except (json.JSONDecodeError, TypeError, KeyError):
        file_path = raw
        resource_id = None
        downloader_id = None

    if not os.path.exists(file_path):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="File not found on disk")

    # 根据文件扩展名推断 MIME 类型
    media_type, _ = mimetypes.guess_type(file_path)
    if media_type is None:
        media_type = "application/octet-stream"

    filename = os.path.basename(file_path)

    # 记录真实下载日志（用于热度统计）
    try:
        db.add(ActivityLog(
            user_id=downloader_id,
            action="resource:download",
            resource_id=resource_id,
            details=f"Downloaded {filename}",
        ))
        await db.flush()
    except Exception:
        # 日志失败不影响下载
        pass

    # 图片/视频/音频/PDF 以 inline 方式展示（浏览器内联预览/播放），其余附件下载
    # SVG 保持 attachment，避免直接打开时执行内嵌脚本
    inline_types = ("video/", "audio/", "image/", "application/pdf")
    is_inline = media_type.startswith(inline_types) and media_type != "image/svg+xml"
    if is_inline:
        if media_type.startswith("video/"):
            # 常见视频格式修正
            ext = os.path.splitext(file_path)[1].lower()
            mime_map = {
                ".mp4": "video/mp4",
                ".webm": "video/webm",
                ".mov": "video/quicktime",
                ".avi": "video/x-msvideo",
                ".mkv": "video/x-matroska",
            }
            media_type = mime_map.get(ext, media_type)

        response = FileResponse(
            file_path,
            media_type=media_type,
            filename=filename,
            content_disposition_type="inline",
        )
        # 显式添加 CORS 头，确保 video/img 标签跨域请求正常
        response.headers["Access-Control-Allow-Origin"] = "*"
        response.headers["Access-Control-Allow-Methods"] = "GET, OPTIONS, HEAD"
        response.headers["Access-Control-Allow-Headers"] = "Range, Content-Type, Authorization"
        response.headers["Accept-Ranges"] = "bytes"
        return response

    return FileResponse(file_path, media_type=media_type, filename=filename)


@router.post("/{resource_id}/share", response_model=MessageResponse)
async def share_resource(
    resource_id: int,
    req: ShareLinkRequest,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """生成分享链接"""
    resource = await get_resource_by_id(db, resource_id, current_user=current_user)
    link = await generate_share_link(
        db, resource, req.expires_in_hours, current_user, base_url=_public_base_url(request)
    )
    return MessageResponse(message="Share link created", detail=link)


@router.get("/shared/{token}")
async def get_shared_resource(token: str, db: AsyncSession = Depends(get_db)):
    """通过分享链接访问资源"""
    r = await get_redis()
    resource_id = await r.get(f"share:{token}")
    if resource_id is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Invalid or expired share link")
    resource = await get_resource_by_id(db, int(resource_id))
    return _resource_to_out(resource)


# ─── 评论 ────────────────────────────────────────────────────────

@router.post("/{resource_id}/comments", response_model=CommentOut, status_code=status.HTTP_201_CREATED)
async def create_comment(
    resource_id: int,
    req: CommentCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """添加评论"""
    comment = await add_comment(db, resource_id, current_user, req)
    return _comment_to_out(comment)

@router.get("/{resource_id}/comments", response_model=PaginatedResponse[CommentOut])
async def list_comments(
    resource_id: int,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """评论列表"""
    comments, total = await get_comments(db, resource_id, page, page_size, user=current_user)
    total_pages = max(1, (total + page_size - 1) // page_size)
    return PaginatedResponse(
        items=[_comment_to_out(c) for c in comments],
        total=total, page=page, page_size=page_size, total_pages=total_pages,
    )


# ─── 辅助 ────────────────────────────────────────────────────────

def _resource_to_out(r) -> ResourceOut:
    return ResourceOut(
        id=r.id,
        filename=r.filename,
        original_name=r.original_name,
        mime_type=r.mime_type,
        size=r.size,
        width=r.width,
        height=r.height,
        duration=r.duration,
        title=r.title,
        description=r.description,
        uploader_id=r.uploader_id,
        uploader_name=r.uploader.username if r.uploader else None,
        category_id=r.category_id,
        project_id=r.project_id,
        is_public=r.is_public,
        tags=[t.name for t in r.tags] if r.tags else [],
        comment_count=len(r.comments) if r.comments else 0,
        created_at=r.created_at,
        updated_at=r.updated_at,
    )


def _to_list_out(r) -> ResourceListOut:
    return ResourceListOut(
        id=r.id,
        filename=r.filename,
        original_name=r.original_name,
        mime_type=r.mime_type,
        size=r.size,
        title=r.title,
        uploader_name=r.uploader.username if r.uploader else None,
        category_id=r.category_id,
        tags=[t.name for t in r.tags] if r.tags else [],
        created_at=r.created_at,
    )


def _comment_to_out(c) -> CommentOut:
    return CommentOut(
        id=c.id,
        resource_id=c.resource_id,
        user_id=c.user_id,
        username=c.user.username if c.user else None,
        content=c.content,
        created_at=c.created_at,
    )
