"""搜索：按类型（含前缀/列表）与标签过滤，关键词可匹配 MIME"""
from tests.conftest import upload_file


async def _seed(client):
    """上传：一张带 tag 的图片、一个带其他标签的视频、一个 PDF"""
    img = await upload_file(
        client, "photo.png", b"\x89PNG\r\n\x1a\nimg", "image/png",
        {"tags": "photo,team", "title": "团队合影"},
    )
    assert img.status_code == 201, img.text
    vid = await upload_file(
        client, "showreel.mp4", b"\x00\x00\x00\x18ftypmp42", "video/mp4",
        {"tags": "video,reel", "title": "作品集"},
    )
    assert vid.status_code == 201, vid.text
    pdf = await upload_file(client, "manual.pdf", b"%PDF-1.4", "application/pdf")
    assert pdf.status_code == 201, pdf.text
    return img.json()["id"], vid.json()["id"], pdf.json()["id"]


async def test_search_by_mime_exact(client, registered_user):
    img_id, vid_id, _ = await _seed(client)

    resp = await client.get("/api/v1/search", params={"mime_type": "video/mp4"})
    assert resp.status_code == 200, resp.text
    ids = [r["id"] for r in resp.json()["items"]]
    assert vid_id in ids and img_id not in ids


async def test_search_by_mime_prefix(client, registered_user):
    """image/* 应匹配所有图片类型"""
    img_id, _, _ = await _seed(client)

    resp = await client.get("/api/v1/search", params={"mime_type": "image/*"})
    assert resp.status_code == 200, resp.text
    ids = [r["id"] for r in resp.json()["items"]]
    assert img_id in ids
    assert resp.json()["total"] == 1


async def test_search_by_mime_list(client, registered_user):
    """逗号分隔的 MIME 列表按 OR 匹配"""
    img_id, vid_id, _ = await _seed(client)

    resp = await client.get(
        "/api/v1/search",
        params={"mime_type": "image/png,application/pdf"},
    )
    assert resp.status_code == 200, resp.text
    ids = [r["id"] for r in resp.json()["items"]]
    assert img_id in ids and vid_id not in ids
    assert resp.json()["total"] == 2


async def test_search_by_tags(client, registered_user):
    """按标签过滤：只返回带该标签的资源"""
    img_id, vid_id, _ = await _seed(client)

    resp = await client.get("/api/v1/search", params={"tags": "video"})
    assert resp.status_code == 200, resp.text
    ids = [r["id"] for r in resp.json()["items"]]
    assert vid_id in ids and img_id not in ids

    resp = await client.get("/api/v1/search", params={"tags": "photo,reel"})
    assert resp.status_code == 200, resp.text
    ids = [r["id"] for r in resp.json()["items"]]
    assert img_id in ids and vid_id in ids


async def test_search_by_type_and_tags_combined(client, registered_user):
    """类型 + 标签组合过滤"""
    img_id, vid_id, _ = await _seed(client)

    # 视频 + 标签 reel → 命中视频；视频 + 标签 photo → 无结果
    resp = await client.get("/api/v1/search", params={"mime_type": "video/*", "tags": "reel"})
    assert resp.status_code == 200, resp.text
    ids = [r["id"] for r in resp.json()["items"]]
    assert vid_id in ids and img_id not in ids

    resp = await client.get("/api/v1/search", params={"mime_type": "video/*", "tags": "photo"})
    assert resp.json()["total"] == 0


async def test_search_keyword_matches_mime(client, registered_user):
    """关键词可匹配 MIME 类型（如输入 png/mp4 命中对应类型）"""
    img_id, vid_id, _ = await _seed(client)

    resp = await client.get("/api/v1/search", params={"q": "mp4"})
    assert resp.status_code == 200, resp.text
    ids = [r["id"] for r in resp.json()["items"]]
    assert vid_id in ids and img_id not in ids
