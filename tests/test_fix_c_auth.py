"""Fix C: 认证修复 - 刷新校验用户、登出吊销 refresh token、登录限流"""
from app.core.security import create_access_token, create_refresh_token, decode_token
from app.utils.redis_client import get_redis


async def test_refresh_works_for_active_user(client, registered_user):
    """正常刷新：返回新 token 可用，旧 refresh 被吊销"""
    _, tokens = registered_user
    resp = await client.post("/api/v1/auth/refresh", json={"refresh_token": tokens["refresh_token"]})
    assert resp.status_code == 200, resp.text
    new_tokens = resp.json()
    assert new_tokens["access_token"]
    assert new_tokens["refresh_token"]

    # 新 access token 可用
    resp = await client.get("/api/v1/users/me", headers={
        "Authorization": f"Bearer {new_tokens['access_token']}"
    })
    assert resp.status_code == 200, resp.text

    # 旧 refresh token 已吊销 → 再刷新失败
    resp = await client.post("/api/v1/auth/refresh", json={"refresh_token": tokens["refresh_token"]})
    assert resp.status_code == 401, resp.text


async def test_refresh_rejected_for_disabled_user(client, registered_user):
    """被禁用用户：即使持有有效 refresh token 也不能刷新"""
    _, tokens = registered_user

    # 管理员禁用该用户
    from app.core.database import async_session
    from app.models.user import User
    from sqlalchemy import select

    async with async_session() as db:
        user = (await db.execute(select(User).where(User.username == "alice"))).scalar_one()
        user.is_active = False
        await db.commit()

    resp = await client.post("/api/v1/auth/refresh", json={"refresh_token": tokens["refresh_token"]})
    assert resp.status_code == 401, resp.text


async def test_refresh_rejected_for_deleted_user(client):
    """用户不存在：refresh 被拒"""
    token = create_refresh_token({"sub": "999999", "username": "ghost"})
    resp = await client.post("/api/v1/auth/refresh", json={"refresh_token": token})
    assert resp.status_code == 401, resp.text


async def test_logout_revokes_both_tokens(client, registered_user):
    """登出后 access 与 refresh token 均不可用"""
    _, tokens = registered_user

    resp = await client.post(
        "/api/v1/auth/logout",
        json={"token": tokens["access_token"], "refresh_token": tokens["refresh_token"]},
    )
    assert resp.status_code == 200, resp.text

    # access token 已失效
    resp = await client.get("/api/v1/users/me")
    assert resp.status_code == 401, resp.text

    # refresh token 已失效
    resp = await client.post("/api/v1/auth/refresh", json={"refresh_token": tokens["refresh_token"]})
    assert resp.status_code == 401, resp.text


async def test_login_rate_limit(client, registered_user):
    """连续 5 次密码错误后触发 429 限流；成功后重置计数"""
    # 先注册用户（registered_user 已注册 alice），清掉失败计数
    r = await get_redis()
    await r.delete("login:fail:alice")

    for _ in range(5):
        resp = await client.post(
            "/api/v1/auth/login", json={"login": "alice", "password": "wrong-pass"}
        )
        assert resp.status_code == 401, resp.text

    # 第 6 次即使密码正确也被限流
    resp = await client.post(
        "/api/v1/auth/login", json={"login": "alice", "password": "password123"}
    )
    assert resp.status_code == 429, resp.text

    # 清空计数后可正常登录
    await r.delete("login:fail:alice")
    resp = await client.post(
        "/api/v1/auth/login", json={"login": "alice", "password": "password123"}
    )
    assert resp.status_code == 200, resp.text
