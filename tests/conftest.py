"""测试基础设施 - 使用真实 PostgreSQL(容器) + Redis(容器)

注意：asyncpg/redis 连接绑定事件循环，因此：
- 会话级 setup 完成后立即 dispose 连接池（在会话循环内）
- 每个测试在自身事件循环内重新 init/close Redis
- 每个测试结束后 dispose 连接池（在测试循环内）
"""
import pytest_asyncio
from httpx import ASGITransport, AsyncClient

from app.core.database import Base, engine
from app.main import app
from app.preload import seed_roles
from app.utils.redis_client import close_redis, init_redis


@pytest_asyncio.fixture(scope="session", autouse=True)
async def setup_environment():
    """建表 + 种子角色（等价于应用 lifespan），完成后释放会话循环内的连接"""
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
        await conn.run_sync(Base.metadata.create_all)
    await seed_roles()
    # 关闭会话循环内创建的连接，避免被函数级测试循环复用
    await engine.dispose()
    yield


@pytest_asyncio.fixture(autouse=True)
async def redis_per_test():
    """每个测试在自己的事件循环内初始化 Redis"""
    await init_redis()
    yield
    await close_redis()


@pytest_asyncio.fixture(autouse=True)
async def clean_db():
    """每个测试前清空数据表（保留角色）"""
    from sqlalchemy import text

    async with engine.begin() as conn:
        existing = set(
            (await conn.execute(
                text("SELECT tablename FROM pg_tables WHERE schemaname='public'")
            )).scalars().all()
        )
        for table in (
            "activity_logs",
            "comments",
            "resource_tags",
            "resources",
            "categories",
            "projects",
            "users",
            "system_settings",
        ):
            if table in existing:
                await conn.execute(text(f"TRUNCATE TABLE {table} RESTART IDENTITY CASCADE"))
    yield
    # 关闭本测试循环创建的连接，防止被下一个测试循环复用
    await engine.dispose()


@pytest_asyncio.fixture
async def client():
    """无 lifespan 的 ASGI 测试客户端"""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://testserver") as c:
        yield c


async def _register(client, username="alice", email="alice@example.com", password="password123"):
    resp = await client.post(
        "/api/v1/auth/register",
        json={"username": username, "email": email, "password": password},
    )
    assert resp.status_code == 201, resp.text
    return resp


@pytest_asyncio.fixture
async def registered_user(client):
    """注册并登录一个普通 member 用户，返回 (client, tokens)"""
    await _register(client)
    resp = await client.post(
        "/api/v1/auth/login",
        json={"login": "alice", "password": "password123"},
    )
    assert resp.status_code == 200, resp.text
    tokens = resp.json()
    client.headers["Authorization"] = f"Bearer {tokens['access_token']}"
    return client, tokens


@pytest_asyncio.fixture
async def admin_user(client):
    """直接创建 admin 用户并登录"""
    from app.core.security import hash_password
    from app.models.role import Role
    from app.models.user import User
    from sqlalchemy import select

    from app.core.database import async_session

    async with async_session() as db:
        role = (await db.execute(select(Role).where(Role.name == "admin"))).scalar_one()
        admin = User(
            username="root",
            email="root@example.com",
            hashed_password=hash_password("password123"),
            role_id=role.id,
        )
        db.add(admin)
        await db.commit()

    resp = await client.post(
        "/api/v1/auth/login",
        json={"login": "root", "password": "password123"},
    )
    assert resp.status_code == 200, resp.text
    client.headers["Authorization"] = f"Bearer {resp.json()['access_token']}"
    return client, resp.json()


async def upload_file(client, filename="test.png", content=b"\x89PNG\r\n\x1a\nfake", mime="image/png", extra=None):
    """上传单个文件"""
    files = {"file": (filename, content, mime)}
    data = extra or {}
    return await client.post("/api/v1/resources/upload", files=files, data=data)


async def make_public_resource(client):
    """上传一个公开资源，返回其 id"""
    resp = await upload_file(client, "public.png", b"pubdata", "image/png", {"is_public": "true"})
    assert resp.status_code == 201, resp.text
    return resp.json()["id"]


async def make_private_resource(client):
    """上传一个私有资源，返回其 id"""
    resp = await upload_file(client, "private.png", b"prvdata", "image/png")
    assert resp.status_code == 201, resp.text
    return resp.json()["id"]
