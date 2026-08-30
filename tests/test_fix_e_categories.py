"""Fix E: 分类树 - 多级嵌套不再触发 MissingGreenlet 500"""


async def test_category_tree_nested_no_crash(client, admin_user):
    """创建三级分类后，GET /categories 返回完整嵌套树（不再 500）"""
    admin_client, _ = admin_user

    # 创建三级分类
    root = await admin_client.post("/api/v1/categories", json={"name": "root"})
    assert root.status_code == 201, root.text
    root_id = root.json()["id"]

    child = await admin_client.post(
        "/api/v1/categories", json={"name": "child", "parent_id": root_id}
    )
    assert child.status_code == 201, child.text
    child_id = child.json()["id"]

    grand = await admin_client.post(
        "/api/v1/categories", json={"name": "grand", "parent_id": child_id}
    )
    assert grand.status_code == 201, grand.text

    # 普通用户（有分类查看权限）读取树
    from tests.conftest import _register

    await _register(client, username="viewer1", email="viewer1@example.com")
    login = await client.post(
        "/api/v1/auth/login", json={"login": "viewer1", "password": "password123"}
    )
    client.headers["Authorization"] = f"Bearer {login.json()['access_token']}"

    resp = await client.get("/api/v1/categories")
    assert resp.status_code == 200, resp.text
    tree = resp.json()
    assert len(tree) == 1
    assert tree[0]["name"] == "root"
    assert tree[0]["children"][0]["name"] == "child"
    assert tree[0]["children"][0]["children"][0]["name"] == "grand"


async def test_category_tree_empty(client, registered_user):
    """无分类时返回空数组"""
    resp = await client.get("/api/v1/categories")
    assert resp.status_code == 200, resp.text
    assert resp.json() == []
