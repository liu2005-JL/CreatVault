"""高级搜索接口"""
from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.core.database import get_db
from app.models.user import User
from app.schemas.search import SearchParams
from app.schemas.resource import ResourceListOut
from app.schemas.common import PaginatedResponse
from app.services.search_service import search_resources

router = APIRouter(prefix="/search", tags=["Search"])


@router.get("", response_model=PaginatedResponse[ResourceListOut])
async def search(
    q: str | None = Query(None),
    tags: str | None = Query(None, description="逗号分隔标签"),
    category_id: int | None = Query(None),
    mime_type: str | None = Query(None),
    uploader_id: int | None = Query(None),
    date_from: str | None = Query(None),
    date_to: str | None = Query(None),
    size_min: int | None = Query(None),
    size_max: int | None = Query(None),
    sort_by: str = Query("created_at"),
    order: str = Query("desc", pattern="^(asc|desc)$"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """高级搜索：支持多条件组合、排序、分页"""
    from datetime import date as date_type

    tag_list = [t.strip() for t in tags.split(",") if t.strip()] if tags else None

    params = SearchParams(
        q=q,
        tags=tag_list,
        category_id=category_id,
        mime_type=mime_type,
        uploader_id=uploader_id,
        date_from=date_type.fromisoformat(date_from) if date_from else None,
        date_to=date_type.fromisoformat(date_to) if date_to else None,
        size_min=size_min,
        size_max=size_max,
        sort_by=sort_by,
        order=order,
        page=page,
        page_size=page_size,
    )

    items, total = await search_resources(db, params)
    total_pages = max(1, (total + page_size - 1) // page_size)

    return PaginatedResponse(
        items=[
            ResourceListOut(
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
            for r in items
        ],
        total=total,
        page=page,
        page_size=page_size,
        total_pages=total_pages,
    )
