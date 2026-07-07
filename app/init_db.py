"""数据库迁移初始化脚本 - 创建默认迁移"""
import asyncio
from app.core.database import engine, Base

# 导入所有模型
from app.models.user import User
from app.models.role import Role
from app.models.resource import Resource
from app.models.category import Category
from app.models.tag import Tag
from app.models.resource_tag import ResourceTag
from app.models.comment import Comment
from app.models.activity_log import ActivityLog
from app.models.project import Project


async def init_db():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    print("[DB] All tables created successfully.")


if __name__ == "__main__":
    asyncio.run(init_db())
