"""初始化脚本：创建默认角色（在首次启动时由应用自动执行）"""
import asyncio
from app.core.database import async_session
from app.models.role import Role, DEFAULT_PERMISSIONS
from sqlalchemy import select


async def seed_roles():
    """创建默认角色：admin, member, viewer"""
    async with async_session() as db:
        for role_name, permissions in DEFAULT_PERMISSIONS.items():
            result = await db.execute(select(Role).where(Role.name == role_name))
            existing = result.scalar_one_or_none()
            if existing is None:
                role = Role(name=role_name, permissions=permissions)
                db.add(role)
                print(f"[Seed] Created role: {role_name}")
            else:
                # 更新权限定义
                existing.permissions = permissions
                print(f"[Seed] Updated role: {role_name}")
        await db.commit()
    print("[Seed] Role seeding complete.")


if __name__ == "__main__":
    asyncio.run(seed_roles())
