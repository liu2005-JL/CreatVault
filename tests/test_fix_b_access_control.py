"""Fix B: 资源访问控制 - 私有资源仅上传者/管理员可见，公开资源所有人可见"""
import pytest

from tests.conftest import make_private_resource, make_public_resource


async def _register_second_user(client, username="bob", email="bob@example.com"):
    resp = await client.post(
        "/api/v1/auth/register",
        json={"username": username, "email": email, "password": "password123"},
    )
    assert resp.status_code == 201, resp.text
    login = await client.post(
        "/api/v1/auth/login", json={"login": username, "password": "password123"}
    )
    assert login.status_code == 200, login.text
    return login.json()["access_token"]


async def test_private_resource_hidden_from_other_member(client, registered_user, admin_user):
    """他人私有资源：不可查看/下载/分享/评论，列表也不可见"""
    alice_client, _ = registered_user
    private_id = await make_private_resource(alice_client)

    # bob 登录
    bob_token = await _register_second_user(client)
    client.headers["Authorization"] = f"Bearer {bob_token}"

    # 详情 403
    resp = await client.get(f"/api/v1/resources/{private_id}")
    assert resp.status_code == 403, resp.text

    # 下载 403
    resp = await client.get(f"/api/v1/resources/{private_id}/download")
    assert resp.status_code == 403, resp.text

    # 分享 403
    resp = await client.post(f"/api/v1/resources/{private_id}/share", json={"expires_in_hours": 24})
    assert resp.status_code == 403, resp.text

    # 评论 403
    resp = await client.post(f"/api/v1/resources/{private_id}/comments", json={"content": "hi"})
    assert resp.status_code == 403, resp.text

    # 列表不可见
    resp = await client.get("/api/v1/resources")
    assert resp.status_code == 200
    ids = [r["id"] for r in resp.json()["items"]]
    assert private_id not in ids


async def test_public_resource_visible_to_everyone(client, registered_user):
    """公开资源：其他成员可查看/下载/分享/评论，列表可见"""
    alice_client, _ = registered_user
    public_id = await make_public_resource(alice_client)

    bob_token = await _register_second_user(client)
    client.headers["Authorization"] = f"Bearer {bob_token}"

    resp = await client.get(f"/api/v1/resources/{public_id}")
    assert resp.status_code == 200, resp.text
    assert resp.json()["is_public"] is True

    resp = await client.get(f"/api/v1/resources/{public_id}/download")
    assert resp.status_code == 200, resp.text
    assert "/download/" in resp.json()["download_url"]

    resp = await client.post(f"/api/v1/resources/{public_id}/share", json={"expires_in_hours": 24})
    assert resp.status_code == 200, resp.text

    resp = await client.post(f"/api/v1/resources/{public_id}/comments", json={"content": "nice"})
    assert resp.status_code == 201, resp.text

    resp = await client.get("/api/v1/resources")
    assert public_id in [r["id"] for r in resp.json()["items"]]


async def test_owner_can_manage_own_resource(client, registered_user):
    """上传者本人可查看/下载/删除自己的私有资源"""
    alice_client, _ = registered_user
    private_id = await make_private_resource(alice_client)

    resp = await alice_client.get(f"/api/v1/resources/{private_id}")
    assert resp.status_code == 200, resp.text

    resp = await alice_client.get(f"/api/v1/resources/{private_id}/download")
    assert resp.status_code == 200, resp.text

    resp = await alice_client.delete(f"/api/v1/resources/{private_id}")
    assert resp.status_code == 200, resp.text


async def test_admin_can_view_all(client, registered_user, admin_user):
    """管理员可见全部资源（含私有）"""
    alice_client, _ = registered_user
    private_id = await make_private_resource(alice_client)

    admin_client, _ = admin_user
    resp = await admin_client.get(f"/api/v1/resources/{private_id}")
    assert resp.status_code == 200, resp.text

    resp = await admin_client.get("/api/v1/resources")
    ids = [r["id"] for r in resp.json()["items"]]
    assert private_id in ids


async def test_cannot_update_others_resource(client, registered_user):
    """他人资源不可修改/删除"""
    alice_client, _ = registered_user
    private_id = await make_private_resource(alice_client)

    bob_token = await _register_second_user(client)
    client.headers["Authorization"] = f"Bearer {bob_token}"

    resp = await client.put(f"/api/v1/resources/{private_id}", json={"title": "hacked"})
    assert resp.status_code == 403, resp.text

    resp = await client.delete(f"/api/v1/resources/{private_id}")
    assert resp.status_code == 403, resp.text
