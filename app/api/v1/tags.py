"""标签管理接口"""
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user, get_current_admin
from app.core.database import get_db
from app.models.user import User
from app.models.tag import Tag
from app.schemas.tag import TagCreate, TagUpdate, TagOut
from app.schemas.common import MessageResponse, PaginatedResponse

router = APIRouter(prefix="/tags", tags=["Tags"])


@router.post("", response_model=TagOut, status_code=status.HTTP_201_CREATED)
async def create_tag(
    req: TagCreate,
    current_user: User = Depends(get_current_admin),
    db: AsyncSession = Depends(get_db),
):
    """创建标签"""
    existing = await db.execute(select(Tag).where(Tag.name == req.name.strip().lower()))
    if existing.scalar_one_or_none():
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Tag already exists")
    tag = Tag(name=req.name.strip().lower())
    db.add(tag)
    await db.flush()
    return _to_out(tag)


@router.get("", response_model=PaginatedResponse[TagOut])
async def list_tags(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=50, ge=1, le=200),
    q: str | None = Query(None, description="搜索标签名"),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """标签列表（支持搜索）"""
    query = select(Tag).order_by(Tag.name)
    count_query = select(func.count()).select_from(Tag)

    if q:
        query = query.where(Tag.name.ilike(f"%{q}%"))
        count_query = count_query.where(Tag.name.ilike(f"%{q}%"))

    total = (await db.execute(count_query)).scalar() or 0
    offset = (page - 1) * page_size
    result = await db.execute(query.offset(offset).limit(page_size))
    tags = list(result.scalars().all())

    total_pages = max(1, (total + page_size - 1) // page_size)
    return PaginatedResponse(
        items=[_to_out(t) for t in tags],
        total=total, page=page, page_size=page_size, total_pages=total_pages,
    )


@router.put("/{tag_id}", response_model=TagOut)
async def update_tag(
    tag_id: int,
    req: TagUpdate,
    current_user: User = Depends(get_current_admin),
    db: AsyncSession = Depends(get_db),
):
    """修改标签名（重名返回 409）"""
    tag = await db.get(Tag, tag_id)
    if tag is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Tag not found")
    new_name = req.name.strip().lower()
    existing = await db.execute(select(Tag).where(Tag.name == new_name, Tag.id != tag_id))
    if existing.scalar_one_or_none():
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Tag already exists")
    tag.name = new_name
    await db.flush()
    return _to_out(tag)


@router.delete("/{tag_id}", response_model=MessageResponse)
async def delete_tag(
    tag_id: int,
    current_user: User = Depends(get_current_admin),
    db: AsyncSession = Depends(get_db),
):
    """删除标签"""
    tag = await db.get(Tag, tag_id)
    if tag is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Tag not found")
    await db.delete(tag)
    return MessageResponse(message="Tag deleted")


def _to_out(t: Tag) -> TagOut:
    return TagOut(id=t.id, name=t.name, created_at=t.created_at)
