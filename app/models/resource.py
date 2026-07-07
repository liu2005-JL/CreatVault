"""资源模型 - 媒体文件核心实体"""
from datetime import datetime, timezone
from sqlalchemy import (
    String, Boolean, BigInteger, DateTime, Integer, Text, Float, ForeignKey, func, Index
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class Resource(Base):
    __tablename__ = "resources"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    filename: Mapped[str] = mapped_column(String(512), nullable=False)
    original_name: Mapped[str] = mapped_column(String(512), nullable=False)
    file_path: Mapped[str] = mapped_column(String(1024), nullable=False)
    mime_type: Mapped[str] = mapped_column(String(128), nullable=False, index=True)
    size: Mapped[int] = mapped_column(BigInteger, nullable=False)

    # 媒体属性
    width: Mapped[int | None] = mapped_column(Integer, default=None)
    height: Mapped[int | None] = mapped_column(Integer, default=None)
    duration: Mapped[float | None] = mapped_column(Float, default=None)

    # 元信息
    title: Mapped[str | None] = mapped_column(String(256), default=None)
    description: Mapped[str | None] = mapped_column(Text, default=None)

    # 归属
    uploader_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("users.id"), nullable=False, index=True
    )
    uploader: Mapped["User"] = relationship("User", back_populates="resources", lazy="selectin")  # type: ignore  # noqa: F821
    category_id: Mapped[int | None] = mapped_column(
        BigInteger, ForeignKey("categories.id"), default=None, index=True
    )
    category: Mapped["Category"] = relationship("Category", back_populates="resources", lazy="selectin")
    project_id: Mapped[int | None] = mapped_column(
        BigInteger, ForeignKey("projects.id"), default=None, index=True
    )
    project: Mapped["Project"] = relationship("Project", back_populates="resources", lazy="selectin")

    is_public: Mapped[bool] = mapped_column(Boolean, default=False)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False
    )
    deleted_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), default=None
    )

    # 关系
    tags: Mapped[list["Tag"]] = relationship(
        "Tag", secondary="resource_tags", back_populates="resources", lazy="selectin"
    )
    comments: Mapped[list["Comment"]] = relationship(
        "Comment", back_populates="resource", lazy="selectin"
    )

    # 复合索引
    __table_args__ = (
        Index("ix_resources_uploader_created", "uploader_id", "created_at"),
        Index("ix_resources_category_created", "category_id", "created_at"),
        Index("ix_resources_mimetype_created", "mime_type", "created_at"),
        Index("ix_resources_size", "size"),
    )
