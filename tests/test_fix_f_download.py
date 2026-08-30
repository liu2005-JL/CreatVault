"""Fix F: 下载/分享 URL 使用真实主机名；真实下载写入操作日志"""
from sqlalchemy import func, select

from app.core.database import async_session
from app.models.activity_log import ActivityLog
from tests.conftest import make_private_resource


async def test_download_url_uses_request_host(client, registered_user):
    """下载链接必须以请求主机为前缀，而非硬编码 localhost:8000"""
    resource_id = await make_private_resource(client)
    resp = await client.get(f"/api/v1/resources/{resource_id}/download")
    assert resp.status_code == 200, resp.text
    url = resp.json()["download_url"]
    assert url.startswith("http://testserver/api/v1/resources/download/"), url
    assert "localhost" not in url


async def test_share_link_is_full_url(client, registered_user):
    """分享链接返回完整 URL"""
    resource_id = await make_private_resource(client)
    resp = await client.post(f"/api/v1/resources/{resource_id}/share", json={"expires_in_hours": 24})
    assert resp.status_code == 200, resp.text
    link = resp.json()["detail"]
    assert link.startswith("http://testserver/api/v1/resources/shared/"), link


async def test_actual_download_writes_activity_log(client, registered_user):
    """真实下载触发 resource:download 日志（热度统计依赖）"""
    resource_id = await make_private_resource(client)

    # 生成下载链接
    resp = await client.get(f"/api/v1/resources/{resource_id}/download")
    url = resp.json()["download_url"]

    # 直接请求下载端点（不经过代理，token 就是凭据）
    token = url.rsplit("/", 1)[-1]
    resp = await client.get(f"/api/v1/resources/download/{token}")
    assert resp.status_code == 200, resp.text
    assert resp.content == b"prvdata"

    async with async_session() as db:
        count = (await db.execute(
            select(func.count()).select_from(ActivityLog).where(
                ActivityLog.action == "resource:download",
                ActivityLog.resource_id == resource_id,
            )
        )).scalar()
    assert count == 1


async def test_share_link_token_works(client, registered_user):
    """通过分享 token 可访问资源"""
    resource_id = await make_private_resource(client)
    resp = await client.post(f"/api/v1/resources/{resource_id}/share", json={"expires_in_hours": 24})
    token = resp.json()["detail"].rsplit("/", 1)[-1]

    resp = await client.get(f"/api/v1/resources/shared/{token}")
    assert resp.status_code == 200, resp.text
    assert resp.json()["id"] == resource_id
