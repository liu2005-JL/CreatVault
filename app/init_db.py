"""数据库迁移初始化脚本 - 创建默认迁移"""
import asyncio
from app.core.database import engine, Base
from app.models import (
    User, Role, Resource, Category, Tag,
    ResourceTag, Comment, ActivityLog, Project,
)


async def init_db():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    print("[DB] All tables created successfully.")


if __name__ == "__main__":
    asyncio.run(init_db())
