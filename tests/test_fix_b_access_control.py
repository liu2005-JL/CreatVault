"""Fix B(revised): 团队成员资源共享 - 成员间可查看/下载/分享/评论，仅上传者/管理员可编辑删除"""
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


async def test_member_can_view_others_resource(client, registered_user):
    """团队成员可以查看/下载/分享/评论其他成员上传的（私有）资源"""
    alice_client, _ = registered_user
    resource_id = await make_private_resource(alice_client)

    bob_token = await _register_second_user(client)
    client.headers["Authorization"] = f"Bearer {bob_token}"

    resp = await client.get(f"/api/v1/resources/{resource_id}")
    assert resp.status_code == 200, resp.text

    resp = await client.get(f"/api/v1/resources/{resource_id}/download")
    assert resp.status_code == 200, resp.text
    assert "/download/" in resp.json()["download_url"]

    resp = await client.post(f"/api/v1/resources/{resource_id}/share", json={"expires_in_hours": 24})
    assert resp.status_code == 200, resp.text

    resp = await client.post(f"/api/v1/resources/{resource_id}/comments", json={"content": "nice"})
    assert resp.status_code == 201, resp.text

    # 列表可见
    resp = await client.get("/api/v1/resources")
    assert resource_id in [r["id"] for r in resp.json()["items"]]


async def test_member_cannot_manage_others_resource(client, registered_user):
    """团队成员不能修改/删除他人资源"""
    alice_client, _ = registered_user
    resource_id = await make_private_resource(alice_client)

    bob_token = await _register_second_user(client)
    client.headers["Authorization"] = f"Bearer {bob_token}"

    resp = await client.put(f"/api/v1/resources/{resource_id}", json={"title": "hacked"})
    assert resp.status_code == 403, resp.text

    resp = await client.delete(f"/api/v1/resources/{resource_id}")
    assert resp.status_code == 403, resp.text


async def test_owner_can_manage_own_resource(client, registered_user):
    """上传者本人可修改/删除自己的资源"""
    alice_client, _ = registered_user
    resource_id = await make_private_resource(alice_client)

    resp = await alice_client.put(f"/api/v1/resources/{resource_id}", json={"title": "mine"})
    assert resp.status_code == 200, resp.text

    resp = await alice_client.delete(f"/api/v1/resources/{resource_id}")
    assert resp.status_code == 200, resp.text


async def test_admin_can_view_and_manage_all(client, registered_user, admin_user):
    """管理员可查看并管理全部资源"""
    alice_client, _ = registered_user
    resource_id = await make_private_resource(alice_client)

    admin_client, _ = admin_user
    resp = await admin_client.get(f"/api/v1/resources/{resource_id}")
    assert resp.status_code == 200, resp.text

    resp = await admin_client.put(f"/api/v1/resources/{resource_id}", json={"title": "admin edit"})
    assert resp.status_code == 200, resp.text


async def test_deleted_resource_invisible(client, registered_user):
    """软删除后的资源对成员不可见/不可访问"""
    alice_client, _ = registered_user
    resource_id = await make_private_resource(alice_client)

    resp = await alice_client.delete(f"/api/v1/resources/{resource_id}")
    assert resp.status_code == 200, resp.text

    bob_token = await _register_second_user(client)
    client.headers["Authorization"] = f"Bearer {bob_token}"

    resp = await client.get(f"/api/v1/resources/{resource_id}")
    assert resp.status_code == 404, resp.text

    resp = await client.get("/api/v1/resources")
    assert resource_id not in [r["id"] for r in resp.json()["items"]]
