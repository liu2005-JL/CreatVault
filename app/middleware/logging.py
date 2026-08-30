"""活动日志中间件"""
import time
import json
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request

from app.core.context import request_ip


class ActivityLoggingMiddleware(BaseHTTPMiddleware):
    """请求日志中间件 - 记录请求方法和路径，并向上下文写入客户端 IP"""

    async def dispatch(self, request: Request, call_next):
        start = time.perf_counter()
        # 写入客户端 IP 供 _log_activity 使用
        request_ip.set(request.client.host if request.client else None)
        response = await call_next(request)
        elapsed_ms = int((time.perf_counter() - start) * 1000)
        response.headers["X-Process-Time-Ms"] = str(elapsed_ms)
        return response
