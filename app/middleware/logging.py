"""活动日志中间件"""
import time
import json
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request


class ActivityLoggingMiddleware(BaseHTTPMiddleware):
    """请求日志中间件 - 记录请求方法和路径"""

    async def dispatch(self, request: Request, call_next):
        start = time.perf_counter()
        response = await call_next(request)
        elapsed_ms = int((time.perf_counter() - start) * 1000)
        response.headers["X-Process-Time-Ms"] = str(elapsed_ms)
        return response
