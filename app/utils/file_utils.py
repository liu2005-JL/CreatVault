"""工具函数 - 文件操作"""
import os
import uuid
import mimetypes
from pathlib import Path

ALLOWED_MIME_TYPES = {
    "image/jpeg", "image/png", "image/gif", "image/webp", "image/svg+xml",
    "video/mp4", "video/webm", "video/quicktime",
    "audio/mpeg", "audio/wav", "audio/ogg",
    "application/pdf",
    "application/zip", "application/x-rar-compressed",
}


def generate_filename(original_name: str) -> str:
    """生成唯一文件名：UUID + 原始扩展名"""
    ext = Path(original_name).suffix.lower()
    return f"{uuid.uuid4().hex}{ext}"


def detect_mime_type(filepath: str) -> str:
    """根据文件路径检测 MIME 类型"""
    mime_type, _ = mimetypes.guess_type(filepath)
    return mime_type or "application/octet-stream"


def ensure_upload_dir(base_dir: str, subdir: str | None = None) -> str:
    """确保上传目录存在，返回完整路径"""
    path = Path(base_dir)
    if subdir:
        path = path / subdir
    path.mkdir(parents=True, exist_ok=True)
    return str(path)
