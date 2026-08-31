"""高级搜索服务"""
from sqlalchemy import select, func, or_, and_
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.resource import Resource
from app.models.tag import Tag
from app.schemas.search import SearchParams


async def search_resources(
    db: AsyncSession,
    params: SearchParams,
) -> tuple[list[Resource], int]:
    """高级搜索（复合条件）"""
    query = select(Resource).options(
        selectinload(Resource.tags),
        selectinload(Resource.uploader),
    )

    conditions = []

    # 全文搜索（含 MIME 类型，输入 "png"/"mp4" 也能命中）
    if params.q:
        conditions.append(
            or_(
                Resource.original_name.ilike(f"%{params.q}%"),
                Resource.filename.ilike(f"%{params.q}%"),
                Resource.title.ilike(f"%{params.q}%"),
                Resource.description.ilike(f"%{params.q}%"),
                Resource.mime_type.ilike(f"%{params.q}%"),
            )
        )

    # 标签
    if params.tags:
        query = query.join(Resource.tags).where(Tag.name.in_(params.tags))
        query = query.group_by(Resource.id)

    # 分类
    if params.category_id is not None:
        conditions.append(Resource.category_id == params.category_id)

    # 类型：支持精确值、逗号分隔列表、"image/*" 前缀匹配
    if params.mime_type:
        parts = [p.strip() for p in params.mime_type.split(",") if p.strip()]
        mime_conds = []
        for m in parts:
            if m.endswith("/*"):
                mime_conds.append(Resource.mime_type.startswith(m[:-1]))
            else:
                mime_conds.append(Resource.mime_type == m)
        if mime_conds:
            conditions.append(or_(*mime_conds))

    # 上传者
    if params.uploader_id is not None:
        conditions.append(Resource.uploader_id == params.uploader_id)

    # 时间范围
    if params.date_from:
        conditions.append(Resource.created_at >= params.date_from)
    if params.date_to:
        conditions.append(Resource.created_at <= params.date_to)

    # 文件大小
    if params.size_min is not None:
        conditions.append(Resource.size >= params.size_min)
    if params.size_max is not None:
        conditions.append(Resource.size <= params.size_max)

    # 排除软删除
    conditions.append(Resource.deleted_at.is_(None))

    query = query.where(and_(*conditions))

    # 排序
    sort_col = getattr(Resource, params.sort_by, Resource.created_at)
    query = query.order_by(sort_col.asc() if params.order == "asc" else sort_col.desc())

    # 计数
    count_query = select(func.count()).select_from(query.subquery())
    total = (await db.execute(count_query)).scalar() or 0

    # 分页
    offset = (params.page - 1) * params.page_size
    results = await db.execute(query.offset(offset).limit(params.page_size))
    items = list(results.scalars().all())

    return items, total
