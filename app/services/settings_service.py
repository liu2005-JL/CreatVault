"""系统设置读写服务 - 持久化到 system_settings 表"""
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings as app_settings
from app.models.system_setting import SystemSetting


async def get_setting(db: AsyncSession, key: str, default=None):
    """读取设置；类型跟随 default 进行转换"""
    result = await db.execute(select(SystemSetting).where(SystemSetting.key == key))
    row = result.scalar_one_or_none()
    if row is None:
        return default
    value = row.value
    if isinstance(default, bool):
        return value.lower() in ("1", "true", "yes", "on")
    if isinstance(default, int):
        try:
            return int(value)
        except (TypeError, ValueError):
            return default
    return value


async def set_setting(db: AsyncSession, key: str, value) -> None:
    """写入/更新设置"""
    result = await db.execute(select(SystemSetting).where(SystemSetting.key == key))
    row = result.scalar_one_or_none()
    if row is None:
        db.add(SystemSetting(key=key, value=str(value)))
    else:
        row.value = str(value)


async def get_storage_quota_mb(db: AsyncSession) -> int:
    """存储配额 (MB)，缺省用配置默认值"""
    return await get_setting(db, "storage_quota_mb", app_settings.DEFAULT_STORAGE_QUOTA_MB)


async def get_allow_registration(db: AsyncSession) -> bool:
    """是否开放注册，缺省开放"""
    return await get_setting(db, "allow_registration", True)
