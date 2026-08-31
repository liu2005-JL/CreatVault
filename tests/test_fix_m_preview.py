"""Fix M: 资源预览 - inline 内容分发 + 公开主机 URL"""
from tests.conftest import upload_file


async def _get_download_token(client, resource_id):
    resp = await client.get(f"/api/v1/resources/{resource_id}/download")
    assert resp.status_code == 200, resp.text
    return resp.json()["download_url"].rsplit("/", 1)[-1]


async def _fetch_download(client, token):
    return await client.get(f"/api/v1/resources/download/{token}")


async def test_image_served_inline(client, registered_user):
    """图片以 inline 方式返回（浏览器可直接预览，而非强制下载）"""
    resp = await upload_file(client, "preview.png", b"\x89PNG\r\n\x1a\npreview", "image/png")
    assert resp.status_code == 201, resp.text
    token = await _get_download_token(client, resp.json()["id"])

    dl = await _fetch_download(client, token)
    assert dl.status_code == 200
    assert dl.headers["content-type"].startswith("image/png")
    assert dl.headers["content-disposition"].startswith("inline"), dl.headers


async def test_video_served_inline_with_range(client, registered_user):
    """视频以 inline + Accept-Ranges 返回（支持浏览器流式播放）"""
    resp = await upload_file(client, "preview.mp4", b"\x00\x00\x00\x18ftypmp42fake", "video/mp4")
    assert resp.status_code == 201, resp.text
    token = await _get_download_token(client, resp.json()["id"])

    dl = await _fetch_download(client, token)
    assert dl.status_code == 200
    assert dl.headers["content-type"].startswith("video/mp4")
    assert dl.headers["content-disposition"].startswith("inline"), dl.headers
    assert dl.headers.get("accept-ranges") == "bytes"


async def test_pdf_served_inline(client, registered_user):
    """PDF 以 inline 返回（浏览器内预览）"""
    resp = await upload_file(client, "doc.pdf", b"%PDF-1.4 fake", "application/pdf")
    assert resp.status_code == 201, resp.text
    token = await _get_download_token(client, resp.json()["id"])

    dl = await _fetch_download(client, token)
    assert dl.status_code == 200
    assert dl.headers["content-type"].startswith("application/pdf")
    assert dl.headers["content-disposition"].startswith("inline"), dl.headers


async def test_archive_served_as_attachment(client, registered_user):
    """压缩包等附件类型保持下载行为（attachment）"""
    resp = await upload_file(client, "bundle.zip", b"PK\x03\x04 fake", "application/zip")
    assert resp.status_code == 201, resp.text
    token = await _get_download_token(client, resp.json()["id"])

    dl = await _fetch_download(client, token)
    assert dl.status_code == 200
    assert dl.headers["content-disposition"].startswith("attachment"), dl.headers


async def test_download_url_honors_forwarded_host(client, registered_user):
    """下载链接优先使用 X-Forwarded-Host（反向代理场景）"""
    resp = await upload_file(client, "fwd.png", b"data", "image/png")
    assert resp.status_code == 201, resp.text
    rid = resp.json()["id"]

    # 携带转发头请求
    dl = await client.get(
        f"/api/v1/resources/{rid}/download",
        headers={"X-Forwarded-Host": "files.example.com", "X-Forwarded-Proto": "https"},
    )
    assert dl.status_code == 200
    url = dl.json()["download_url"]
    assert url.startswith("https://files.example.com/api/v1/resources/download/"), url
