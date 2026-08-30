"""Fix G: 热度榜评论数不再重复计算；存储配额动态读取"""
from app.core.config import settings
from app.core.database import async_session
from app.services.settings_service import set_setting
from tests.conftest import make_private_resource


async def test_hot_resources_comments_not_double_counted(client, registered_user, admin_user):
    """2 条评论 + 2 条 comment 日志 → 热度榜 comments 应为 2 而非 4"""
    alice_client, _ = registered_user
    resource_id = await make_private_resource(alice_client)

    for content in ("first", "second"):
        resp = await alice_client.post(
            f"/api/v1/resources/{resource_id}/comments", json={"content": content}
        )
        assert resp.status_code == 201, resp.text

    admin_client, _ = admin_user
    resp = await admin_client.get("/api/v1/analytics/hot-resources")
    assert resp.status_code == 200, resp.text
    items = resp.json()
    target = next((x for x in items if x["resource_id"] == resource_id), None)
    assert target is not None, items
    assert target["comments"] == 2, target


async def test_storage_summary_quota_dynamic(client, admin_user):
    """storage-summary 的配额反映 system_settings 中的动态值"""
    async with async_session() as db:
        await set_setting(db, "storage_quota_mb", 1024)
        await db.commit()

    admin_client, _ = admin_user
    resp = await admin_client.get("/api/v1/analytics/storage-summary")
    assert resp.status_code == 200, resp.text
    assert resp.json()["quota"] == 1024 * 1024 * 1024

    # 恢复
    async with async_session() as db:
        await set_setting(db, "storage_quota_mb", settings.DEFAULT_STORAGE_QUOTA_MB)
        await db.commit()
