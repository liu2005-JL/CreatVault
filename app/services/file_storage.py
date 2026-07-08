"""文件存储抽象层 - 支持本地和 MinIO"""
import asyncio
import os
import shutil
from pathlib import Path
from typing import BinaryIO

from app.core.config import settings


class LocalFileStorage:
    """本地文件系统存储"""

    def __init__(self, base_dir: str = None):
        self.base_dir = Path(base_dir or settings.UPLOAD_DIR)

    def ensure_dir(self, subdir: str = "") -> Path:
        path = self.base_dir / subdir
        path.mkdir(parents=True, exist_ok=True)
        return path

    async def save(self, file: BinaryIO, filename: str, subdir: str = "") -> str:
        """异步保存文件到本地（I/O 放入线程池避免阻塞事件循环）"""
        target_dir = self.ensure_dir(subdir)
        filepath = target_dir / filename

        def _write():
            with open(filepath, "wb") as f:
                shutil.copyfileobj(file, f)

        await asyncio.get_event_loop().run_in_executor(None, _write)

        return str(filepath)

    async def delete(self, filepath: str) -> bool:
        """删除文件"""
        try:
            path = Path(filepath)
            if path.exists():
                path.unlink()
            return True
        except Exception:
            return False

    def get_full_path(self, filepath: str) -> str:
        return str(self.base_dir / filepath)


file_storage = LocalFileStorage()
