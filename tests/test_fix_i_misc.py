"""Fix I: 杂项后端修复 - 标签重名、日期参数、列表排序、IP 日志、Redis 降级、旧标签响应、配额回收"""
import pytest
from sqlalchemy import func, select

from app.core.database import async_session
from app.models.activity_log import ActivityLog
from app.models.user import User
from tests.conftest import make_private_resource


# ─── 标签重名 409 ───────────────────────────────────────────────

async def test_tag_rename_conflict_returns_409(client, admin_user):
    admin_client, _ = admin_user

    for name in ("alpha", "beta"):
        resp = await admin_client.post("/api/v1/tags", json={"name": name})
        assert resp.status_code == 201, resp.text

    alpha_id = (await admin_client.get("/api/v1/tags?q=alpha")).json()["items"][0]["id"]
    resp = await admin_client.put(f"/api/v1/tags/{alpha_id}", json={"name": "beta"})
    assert resp.status_code == 409, resp.text

    resp = await admin_client.put(f"/api/v1/tags/{alpha_id}", json={"name": "gamma"})
    assert resp.status_code == 200, resp.text


# ─── 日期参数非法值返回 422 而非 500 ─────────────────────────────

async def test_bad_date_returns_422_not_500(client, admin_user):
    admin_client, _ = admin_user
    resp = await admin_client.get("/api/v1/analytics/upload-trends?start_date=not-a-date")
    assert resp.status_code == 422, resp.text

    resp = await admin_client.get("/api/v1/analytics/hot-resources?start_date=2026-13-99")
    assert resp.status_code == 422, resp.text


# ─── 用户列表排序稳定 ────────────────────────────────────────────

async def test_user_list_ordered(client, admin_user):
    from tests.conftest import _register

    await _register(client, username="user1", email="u1@example.com")
    await _register(client, username="user2", email="u2@example.com")

    admin_client, _ = admin_user
    resp = await admin_client.get("/api/v1/users?page=1&page_size=100")
    assert resp.status_code == 200, resp.text
    ids = [u["id"] for u in resp.json()["items"]]
    assert ids == sorted(ids)


# ─── 操作日志记录客户端 IP ───────────────────────────────────────

async def test_activity_log_records_ip(client, registered_user):
    resource_id = await make_private_resource(client)
    async with async_session() as db:
        log = (await db.execute(
            select(ActivityLog).where(
                ActivityLog.action == "resource:upload",
                ActivityLog.resource_id == resource_id,
            )
        )).scalar_one_or_none()
        assert log is not None
        # ASGI 测试客户端会带一个 client host
        assert log.ip_address is not None


# ─── 更新标签后响应不返回空标签 ──────────────────────────────────

async def test_update_tags_returns_new_tags(client, registered_user):
    resource_id = await make_private_resource(client)
    resp = await client.put(
        f"/api/v1/resources/{resource_id}",
        json={"tags": ["new1", "new2"]},
    )
    assert resp.status_code == 200, resp.text
    assert set(resp.json()["tags"]) == {"new1", "new2"}


# ─── 软删除回收配额 ─────────────────────────────────────────────

async def test_soft_delete_refunds_storage(client, registered_user):
    resource_id = await make_private_resource(client)

    resp = await client.delete(f"/api/v1/resources/{resource_id}")
    assert resp.status_code == 200, resp.text

    async with async_session() as db:
        user = (await db.execute(select(User).where(User.username == "alice"))).scalar_one()
        assert user.storage_used == 0
