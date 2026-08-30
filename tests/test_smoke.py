"""基础设施冒烟测试"""
import pytest
from httpx import ASGITransport, AsyncClient

from app.main import app


async def test_health():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://testserver") as c:
        resp = await c.get("/health")
    assert resp.status_code == 200
    assert resp.json()["status"] == "ok"


async def test_register_login_smoke(client):
    resp = await client.post(
        "/api/v1/auth/register",
        json={"username": "smoke", "email": "smoke@example.com", "password": "password123"},
    )
    assert resp.status_code == 201, resp.text
    resp = await client.post(
        "/api/v1/auth/login",
        json={"login": "smoke", "password": "password123"},
    )
    assert resp.status_code == 200, resp.text
    assert "access_token" in resp.json()
