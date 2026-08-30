"""Fix A: 启动时自动建表+种子角色；注册使用真实 member 角色而非硬编码 ID"""
from httpx import ASGITransport, AsyncClient
from sqlalchemy import select, text

from app.core.database import async_session, engine
from app.main import app
from app.models.role import Role
from app.models.user import User


async def test_lifespan_creates_tables_and_seeds_roles():
    """lifespan 必须自动建表并创建 admin/member/viewer 三个角色"""
    async with engine.begin() as conn:
        await conn.execute(text("DROP SCHEMA public CASCADE"))
        await conn.execute(text("CREATE SCHEMA public"))

    async with app.router.lifespan_context(app):
        async with async_session() as db:
            roles = (await db.execute(select(Role))).scalars().all()
            assert {r.name for r in roles} == {"admin", "member", "viewer"}

        # 全新库上注册应成功且分配到 member 角色
        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://testserver"
        ) as c:
            resp = await c.post(
                "/api/v1/auth/register",
                json={"username": "fresh", "email": "fresh@example.com", "password": "password123"},
            )
            assert resp.status_code == 201, resp.text

            login = await c.post(
                "/api/v1/auth/login", json={"login": "fresh", "password": "password123"}
            )
            assert login.status_code == 200, login.text
            c.headers["Authorization"] = f"Bearer {login.json()['access_token']}"

            me = await c.get("/api/v1/users/me")
            assert me.status_code == 200, me.text
            assert me.json()["role_name"] == "member"

        async with async_session() as db:
            member_role = (await db.execute(select(Role).where(Role.name == "member"))).scalar_one()
            user = (await db.execute(select(User).where(User.username == "fresh"))).scalar_one()
            assert user.role_id == member_role.id


async def test_register_assigns_member_role(client):
    """正常路径下注册用户角色为 member（通过 conftest 已种子的角色）"""
    resp = await client.post(
        "/api/v1/auth/register",
        json={"username": "bob", "email": "bob@example.com", "password": "password123"},
    )
    assert resp.status_code == 201, resp.text

    login = await client.post("/api/v1/auth/login", json={"login": "bob", "password": "password123"})
    assert login.status_code == 200, login.text
    client.headers["Authorization"] = f"Bearer {login.json()['access_token']}"

    me = await client.get("/api/v1/users/me")
    assert me.status_code == 200, me.text
    assert me.json()["role_name"] == "member"
    assert me.json()["role_id"] is not None
