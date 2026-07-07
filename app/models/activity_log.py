"""操作日志模型"""
from datetime import datetime
from sqlalchemy import String, BigInteger, DateTime, Text, ForeignKey, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class ActivityLog(Base):
    __tablename__ = "activity_logs"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    user_id: Mapped[int | None] = mapped_column(
        BigInteger, ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True
    )
    user: Mapped["User"] = relationship("User", back_populates="activity_logs", lazy="selectin")
    action: Mapped[str] = mapped_column(String(128), nullable=False, index=True)
    resource_id: Mapped[int | None] = mapped_column(BigInteger, default=None)
    details: Mapped[str | None] = mapped_column(Text, default=None)
    ip_address: Mapped[str | None] = mapped_column(String(45), default=None)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
