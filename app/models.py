"""ORM 模型。

业务表统一包含 id / org_id / site_id / created_at / created_by / updated_at / deleted_at（软删除）。
本期导出只读，不做写业务表的接口。
"""
from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
    Uuid,
    func,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    """声明式基类。"""


class TimeStampedModel(Base):
    """统一公共列：主键、租户/站点、审计与软删除。"""

    __abstract__ = True

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    org_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False, index=True)
    site_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False, index=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    created_by: Mapped[str] = mapped_column(String(64), nullable=False, default="system")
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now()
    )
    deleted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class IpProject(TimeStampedModel):
    """IP 项目（一档栏目 / 一个 IP 的发布稿主体）。"""

    __tablename__ = "ip_project"

    title: Mapped[str] = mapped_column(String(200), nullable=False)
    summary: Mapped[str] = mapped_column(Text, nullable=False, default="")
    guest_intro: Mapped[str] = mapped_column(Text, nullable=False, default="")

    outputs: Mapped[list["IpOutput"]] = relationship(
        back_populates="project", cascade="all, delete-orphan", order_by="IpOutput.seq"
    )
    chapters: Mapped[list["IpChapter"]] = relationship(
        back_populates="project", cascade="all, delete-orphan", order_by="IpChapter.seq"
    )
    slices: Mapped[list["IpSlice"]] = relationship(
        back_populates="project", cascade="all, delete-orphan", order_by="IpSlice.seq"
    )


class IpOutput(TimeStampedModel):
    """受审核门禁约束的产出：本期要点（key_point）与入选金句（quote）。"""

    __tablename__ = "ip_output"
    __table_args__ = (
        UniqueConstraint("project_id", "kind", "seq", name="uq_ip_output_project_kind_seq"),
        CheckConstraint("kind in ('key_point', 'quote')", name="ck_ip_output_kind"),
        CheckConstraint(
            "review_status in ('draft', 'pending', 'approved', 'rejected')",
            name="ck_ip_output_review_status",
        ),
    )

    project_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("ip_project.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    kind: Mapped[str] = mapped_column(String(20), nullable=False)
    seq: Mapped[int] = mapped_column(Integer, nullable=False)
    text: Mapped[str] = mapped_column(Text, nullable=False)
    speaker: Mapped[str | None] = mapped_column(String(80), nullable=True)
    at_ms: Mapped[int | None] = mapped_column(Integer, nullable=True)
    review_status: Mapped[str] = mapped_column(String(16), nullable=False, default="draft")
    guest_confirmed: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)

    project: Mapped[IpProject] = relationship(back_populates="outputs")


class IpChapter(TimeStampedModel):
    """章节时间轴。"""

    __tablename__ = "ip_chapter"
    __table_args__ = (UniqueConstraint("project_id", "seq", name="uq_ip_chapter_project_seq"),)

    project_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("ip_project.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    seq: Mapped[int] = mapped_column(Integer, nullable=False)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    start_ms: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    summary: Mapped[str | None] = mapped_column(Text, nullable=True)

    project: Mapped[IpProject] = relationship(back_populates="chapters")


class IpSlice(TimeStampedModel):
    """切片：SRT 导出时每条切片单独一个字幕文件。"""

    __tablename__ = "ip_slice"
    __table_args__ = (UniqueConstraint("project_id", "seq", name="uq_ip_slice_project_seq"),)

    project_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("ip_project.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    seq: Mapped[int] = mapped_column(Integer, nullable=False)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    start_ms: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    end_ms: Mapped[int] = mapped_column(Integer, nullable=False, default=0)

    lines: Mapped[list["IpSliceLine"]] = relationship(
        back_populates="slice", cascade="all, delete-orphan", order_by="IpSliceLine.seq"
    )
    project: Mapped[IpProject] = relationship(back_populates="slices")


class IpSliceLine(TimeStampedModel):
    """切片内的一条字幕，时间戳相对整期节目起点（毫秒）。"""

    __tablename__ = "ip_slice_line"
    __table_args__ = (UniqueConstraint("slice_id", "seq", name="uq_ip_slice_line_slice_seq"),)

    slice_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("ip_slice.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    seq: Mapped[int] = mapped_column(Integer, nullable=False)
    start_ms: Mapped[int] = mapped_column(Integer, nullable=False)
    end_ms: Mapped[int] = mapped_column(Integer, nullable=False)
    text: Mapped[str] = mapped_column(Text, nullable=False)

    slice: Mapped[IpSlice] = relationship(back_populates="lines")


class IpExportAudit(TimeStampedModel):
    """导出审计日志：操作人、时间、格式、文件名、字节数与内容摘要。"""

    __tablename__ = "ip_export_audit"

    project_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("ip_project.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    operator: Mapped[str] = mapped_column(String(64), nullable=False)
    export_format: Mapped[str] = mapped_column(String(8), nullable=False)
    filename: Mapped[str] = mapped_column(String(160), nullable=False)
    byte_size: Mapped[int] = mapped_column(Integer, nullable=False)
    sha256: Mapped[str] = mapped_column(String(64), nullable=False)
    exported_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)

    __table_args__ = (
        CheckConstraint("export_format in ('md', 'docx', 'srt')", name="ck_ip_export_audit_format"),
    )
