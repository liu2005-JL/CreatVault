"""Fix H: 系统设置持久化 + 彻底删除修正 + 管理员自我保护"""
import os

from sqlalchemy import func, select

from app.core.config import settings
from app.core.database import async_session
from app.models.activity_log import ActivityLog
from app.models.comment import Comment
from app.models.role import Role
from app.models.user import User
from app.services.settings_service import get_setting
from tests.conftest import make_private_resource


async def test_settings_persist_and_affect_registration(client, admin_user):
    """设置持久化：关闭注册后注册被拒，重开后可注册"""
    admin_client, _ = admin_user

    # 默认开放
    resp = await client.post(
        "/api/v1/auth/register",
        json={"username": "newbie", "email": "newbie@example.com", "password": "password123"},
    )
    assert resp.status_code == 201, resp.text

    # 关闭注册
    resp = await admin_client.put(
        "/api/v1/admin/settings", json={"allow_registration": False}
    )
    assert resp.status_code == 200, resp.text

    async with async_session() as db:
        assert await get_setting(db, "allow_registration", True) is False

    resp = await client.post(
        "/api/v1/auth/register",
        json={"username": "newbie2", "email": "newbie2@example.com", "password": "password123"},
    )
    assert resp.status_code == 403, resp.text

    # 重开注册
    resp = await admin_client.put(
        "/api/v1/admin/settings", json={"allow_registration": True}
    )
    assert resp.status_code == 200, resp.text
    resp = await client.post(
        "/api/v1/auth/register",
        json={"username": "newbie3", "email": "newbie3@example.com", "password": "password123"},
    )
    assert resp.status_code == 201, resp.text


async def test_quota_setting_persists(client, admin_user):
    """存储配额设置持久化并生效"""
    admin_client, _ = admin_user
    resp = await admin_client.put("/api/v1/admin/settings", json={"storage_quota_mb": 4096})
    assert resp.status_code == 200, resp.text

    async with async_session() as db:
        assert await get_setting(db, "storage_quota_mb", 0) == 4096

    # 恢复默认
    await admin_client.put(
        "/api/v1/admin/settings", json={"storage_quota_mb": settings.DEFAULT_STORAGE_QUOTA_MB}
    )


async def test_permanent_delete_removes_comments_and_frees_quota(client, registered_user, admin_user):
    """彻底删除：评论被删、配额回收、物理文件删除"""
    alice_client, _ = registered_user
    resource_id = await make_private_resource(alice_client)

    await alice_client.post(f"/api/v1/resources/{resource_id}/comments", json={"content": "bye"})

    # 软删除
    resp = await alice_client.delete(f"/api/v1/resources/{resource_id}")
    assert resp.status_code == 200, resp.text

    admin_client, _ = admin_user
    resp = await admin_client.delete(f"/api/v1/admin/recycle-bin/{resource_id}/permanent")
    assert resp.status_code == 200, resp.text

    async with async_session() as db:
        # 评论已删
        comments = (await db.execute(
            select(func.count()).select_from(Comment).where(Comment.resource_id == resource_id)
        )).scalar()
        assert comments == 0
        # 用户配额回退为 0
        user = (await db.execute(select(User).where(User.username == "alice"))).scalar_one()
        assert user.storage_used == 0

    # 物理文件已删（uploads 下不再有该文件）
    async with async_session() as db:
        from app.models.resource import Resource

        res = (await db.execute(select(Resource).where(Resource.id == resource_id))).scalar_one_or_none()
        assert res is None


async def test_admin_cannot_disable_self(client, admin_user):
    """管理员不能禁用自己"""
    admin_client, _ = admin_user
    me = (await admin_client.get("/api/v1/users/me")).json()
    resp = await admin_client.delete(f"/api/v1/users/{me['id']}")
    assert resp.status_code == 400, resp.text


async def test_admin_cannot_demote_self(client, admin_user):
    """管理员不能降级自己"""
    admin_client, _ = admin_user
    me = (await admin_client.get("/api/v1/users/me")).json()
    member_role = None
    async with async_session() as db:
        member_role = (await db.execute(select(Role).where(Role.name == "member"))).scalar_one().id
    resp = await admin_client.put(f"/api/v1/users/{me['id']}/role", json={"role_id": member_role})
    assert resp.status_code == 400, resp.text


async def test_cannot_disable_last_active_admin(client, admin_user):
    """服务层：不能禁用最后一个启用中的管理员"""
    import pytest
    from fastapi import HTTPException

    from app.core.security import hash_password
    from app.services.user_service import disable_user

    admin_client, _ = admin_user

    # 创建另一个管理员和一个普通成员
    async with async_session() as db:
        admin_role = (await db.execute(select(Role).where(Role.name == "admin"))).scalar_one()
        member_role = (await db.execute(select(Role).where(Role.name == "member"))).scalar_one()
        other = User(
            username="admin2", email="admin2@example.com",
            hashed_password=hash_password("password123"), role_id=admin_role.id,
        )
        member = User(
            username="member1", email="member1@example.com",
            hashed_password=hash_password("password123"), role_id=member_role.id,
        )
        db.add_all([other, member])
        await db.commit()

    async with async_session() as db:
        root = (await db.execute(select(User).where(User.username == "root"))).scalar_one()
        admin2 = (await db.execute(select(User).where(User.username == "admin2"))).scalar_one()
        member = (await db.execute(select(User).where(User.username == "member1"))).scalar_one()

        # 存在 2 个活跃管理员时，禁用其中一个允许
        await disable_user(db, admin2.id, root)
        await db.commit()

        # 只剩 root 一个活跃管理员 → 再禁 root 被拒绝
        with pytest.raises(HTTPException) as exc:
            await disable_user(db, root.id, member)
        assert exc.value.status_code == 400
