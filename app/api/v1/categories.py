"""分类管理接口"""
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.api.deps import get_current_user, get_current_admin
from app.core.database import get_db
from app.models.user import User
from app.models.category import Category
from app.models.resource import Resource
from app.schemas.category import CategoryCreate, CategoryUpdate, CategoryOut
from app.schemas.common import MessageResponse

router = APIRouter(prefix="/categories", tags=["Categories"])


@router.post("", response_model=CategoryOut, status_code=status.HTTP_201_CREATED)
async def create_category(
    req: CategoryCreate,
    current_user: User = Depends(get_current_admin),
    db: AsyncSession = Depends(get_db),
):
    """创建分类"""
    if req.parent_id is not None:
        parent = await db.get(Category, req.parent_id)
        if parent is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Parent category not found")

    cat = Category(name=req.name, parent_id=req.parent_id, created_by=current_user.id)
    db.add(cat)
    await db.flush()
    return _to_out(cat)


@router.get("", response_model=list[CategoryOut])
async def list_categories(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """分类树（嵌套结构）"""
    result = await db.execute(select(Category).order_by(Category.name))
    all_cats = result.scalars().all()

    # 在 Python 中构建树：避免访问未预加载的 ORM 关系
    # （lazy="selectin" 未预加载时在异步下触发惰性 SQL 会抛 MissingGreenlet）
    by_parent: dict[int | None, list[Category]] = {}
    for c in all_cats:
        by_parent.setdefault(c.parent_id, []).append(c)

    def build(parent_id: int | None) -> list[CategoryOut]:
        nodes = []
        for c in by_parent.get(parent_id, []):
            nodes.append(
                CategoryOut(
                    id=c.id,
                    name=c.name,
                    parent_id=c.parent_id,
                    created_at=c.created_at,
                    children=build(c.id),
                )
            )
        return nodes

    return build(None)


@router.put("/{cat_id}", response_model=CategoryOut)
async def rename_category(
    cat_id: int,
    req: CategoryUpdate,
    current_user: User = Depends(get_current_admin),
    db: AsyncSession = Depends(get_db),
):
    """重命名分类"""
    cat = await db.get(Category, cat_id)
    if cat is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Category not found")
    cat.name = req.name
    await db.flush()
    return _to_out(cat)


@router.delete("/{cat_id}", response_model=MessageResponse)
async def delete_category(
    cat_id: int,
    current_user: User = Depends(get_current_admin),
    db: AsyncSession = Depends(get_db),
):
    """删除分类（需无子分类且无资源关联）"""
    cat = await db.get(Category, cat_id)
    if cat is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Category not found")

    # 检查子分类
    child_count = (await db.execute(
        select(func.count()).select_from(Category).where(Category.parent_id == cat_id)
    )).scalar() or 0
    if child_count > 0:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Cannot delete: has subcategories")

    # 检查关联资源
    res_count = (await db.execute(
        select(func.count()).select_from(Resource).where(
            Resource.category_id == cat_id, Resource.deleted_at.is_(None)
        )
    )).scalar() or 0
    if res_count > 0:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Cannot delete: has resources")

    await db.delete(cat)
    return MessageResponse(message="Category deleted")


def _to_out(c: Category) -> CategoryOut:
    return CategoryOut(
        id=c.id,
        name=c.name,
        parent_id=c.parent_id,
        created_at=c.created_at,
        children=[],
    )


def _to_tree(c: Category) -> CategoryOut:
    return CategoryOut(
        id=c.id,
        name=c.name,
        parent_id=c.parent_id,
        created_at=c.created_at,
        children=[_to_tree(child) for child in (c.children or [])],
    )
