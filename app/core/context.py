"""请求级上下文变量"""
from contextvars import ContextVar

# 当前请求的客户端 IP（由 ActivityLoggingMiddleware 设置）
request_ip: ContextVar[str | None] = ContextVar("request_ip", default=None)
