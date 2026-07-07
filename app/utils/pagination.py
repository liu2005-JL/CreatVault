"""分页工具"""
from math import ceil
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.schemas.common import PaginatedResponse


async def paginate(
    db: AsyncSession,
    query,
    page: int = 1,
    page_size: int = 20,
    max_page_size: int = 100,
) -> PaginatedResponse:
    """通用分页查询"""
    page = max(1, page)
    page_size = min(max(1, page_size), max_page_size)

    # 查询总数
    count_query = select(func.count()).select_from(query.subquery())
    total_result = await db.execute(count_query)
    total = total_result.scalar() or 0

    total_pages = max(1, ceil(total / page_size))

    # 查询分页数据
    offset = (page - 1) * page_size
    result = await db.execute(query.offset(offset).limit(page_size))
    items = list(result.scalars().all())

    return PaginatedResponse(
        items=items,
        total=total,
        page=page,
        page_size=page_size,
        total_pages=total_pages,
    )
