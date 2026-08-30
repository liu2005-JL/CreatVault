"""Fix D: 上传安全 - MIME 校验不信任客户端、大小上限、流式写入、批量元数据、动态配额"""
import pytest

from app.core.config import settings
from app.core.database import async_session
from app.services.settings_service import set_setting
from tests.conftest import upload_file


async def test_reject_spoofed_content_type(client, registered_user):
    """客户端把 .exe 伪装成 image/png 也必须被拒绝（以扩展名为准）"""
    resp = await upload_file(client, "evil.exe", b"MZ\x90\x00executable", "image/png")
    assert resp.status_code == 400, resp.text
    assert "Unsupported" in resp.json()["detail"]


async def test_accept_file_by_extension_ignoring_client_mime(client, registered_user):
    """扩展名是 png 即按 png 接受，即使客户端声称 text/html"""
    resp = await upload_file(client, "good.png", b"\x89PNG\r\n\x1a\nrealdata", "text/html")
    assert resp.status_code == 201, resp.text
    assert resp.json()["mime_type"] == "image/png"


async def test_reject_unknown_extension(client, registered_user):
    """未知扩展名（无法识别类型）应被拒绝"""
    resp = await upload_file(client, "payload.xyz", b"blah", "application/octet-stream")
    assert resp.status_code == 400, resp.text


async def test_max_upload_size_enforced(client, registered_user):
    """超过 MAX_UPLOAD_SIZE_MB 的文件返回 413"""
    original = settings.MAX_UPLOAD_SIZE_MB
    settings.MAX_UPLOAD_SIZE_MB = 1  # 1 MB
    try:
        big = b"a" * (2 * 1024 * 1024)
        resp = await upload_file(client, "big.png", big, "image/png")
        assert resp.status_code == 413, resp.text
        # 小文件正常
        resp = await upload_file(client, "small.png", b"small", "image/png")
        assert resp.status_code == 201, resp.text
    finally:
        settings.MAX_UPLOAD_SIZE_MB = original


async def test_batch_upload_applies_metadata(client, registered_user):
    """批量上传：title/description/tags 应用到每个文件"""
    files = [
        ("files", ("a.png", b"aaa", "image/png")),
        ("files", ("b.png", b"bbb", "image/png")),
    ]
    resp = await client.post(
        "/api/v1/resources/upload/batch",
        files=files,
        data={"title": "Batch Title", "tags": "batch,tag"},
    )
    assert resp.status_code == 201, resp.text
    items = resp.json()
    assert len(items) == 2
    for item in items:
        assert item["title"] == "Batch Title"
        assert set(item["tags"]) == {"batch", "tag"}


async def test_quota_read_from_system_settings(client, registered_user):
    """配额从 system_settings 动态读取：配额调小后上传被拒"""
    async with async_session() as db:
        await set_setting(db, "storage_quota_mb", 0)  # 0 MB
        await db.commit()

    resp = await upload_file(client, "any.png", b"data", "image/png")
    assert resp.status_code == 413, resp.text

    # 恢复
    async with async_session() as db:
        await set_setting(db, "storage_quota_mb", settings.DEFAULT_STORAGE_QUOTA_MB)
        await db.commit()

    resp = await upload_file(client, "any2.png", b"data", "image/png")
    assert resp.status_code == 201, resp.text
