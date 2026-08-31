"""创建管理员账号

用法（在 app 容器或本地虚拟环境内）:
    python -m app.create_admin
    # 或指定账号:
    ADMIN_USERNAME=root ADMIN_EMAIL=root@example.com ADMIN_PASSWORD=yourpass python -m app.create_admin
"""
import asyncio
import os

from sqlalchemy import select

from app.core.database import async_session
from app.core.security import hash_password
from app.models.role import Role
from app.models.user import User


async def create_admin() -> int:
    username = os.environ.get("ADMIN_USERNAME", "admin")
    email = os.environ.get("ADMIN_EMAIL", "admin@creatvault.local")
    password = os.environ.get("ADMIN_PASSWORD", "")
    if len(password) < 8:
        print("[create_admin] ADMIN_PASSWORD 必须至少 8 个字符")
        return 1

    async with async_session() as db:
        role = (await db.execute(select(Role).where(Role.name == "admin"))).scalar_one_or_none()
        if role is None:
            print("[create_admin] admin 角色不存在，请先执行 python -m app.preload")
            return 1

        existing = (
            await db.execute(
                select(User).where((User.username == username) | (User.email == email))
            )
        ).scalar_one_or_none()
        if existing is not None:
            print(f"[create_admin] 用户已存在: {username} / {email}")
            return 1

        user = User(
            username=username,
            email=email,
            hashed_password=hash_password(password),
            nickname="Administrator",
            role_id=role.id,
        )
        db.add(user)
        await db.commit()
        print(f"[create_admin] 管理员创建成功: {username} / {email}")
    return 0


if __name__ == "__main__":
    raise SystemExit(asyncio.run(create_admin()))
