"""SQLAlchemy 2.0 ORM models for Issue Log Workbench — EAV schema."""
from __future__ import annotations

import re
from datetime import datetime, timezone
from typing import Optional

from sqlalchemy import (
    Date,
    DateTime,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


# Column name patterns that auto-infer markdown or image type.
_MARKDOWN_WORDS = {"note", "notes", "description", "desc", "detail", "details",
                   "comment", "comments", "markdown", "body", "content", "text",
                   "readme", "summary", "narrative"}
_IMAGE_WORDS = {"screenshot", "image", "photo", "picture", "img", "thumbnail",
                "icon", "attachment", "graphic"}


def _infer_col_type(name: str) -> str:
    words = set(re.split(r"[\s_/\-]+", name.lower().strip()))
    if words & _IMAGE_WORDS:
        return "image"
    if words & _MARKDOWN_WORDS:
        return "markdown"
    return "text"


class Base(DeclarativeBase):
    """Declarative base for all ORM models."""


class Column(Base):
    """Registry of every column name ever imported.

    Attributes:
        id: Primary key.
        name: Exact column header string (unique).
        col_type: Rendering hint — 'text', 'markdown', or 'image'.
        display_order: Position in the list/detail views.
    """

    __tablename__ = "columns"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(500), nullable=False, unique=True)
    col_type: Mapped[str] = mapped_column(String(20), nullable=False, default="text")
    display_order: Mapped[int] = mapped_column(Integer, nullable=False, default=0)

    issue_values: Mapped[list["IssueValue"]] = relationship(
        "IssueValue", back_populates="column", cascade="all, delete-orphan"
    )

    def __repr__(self) -> str:  # pragma: no cover
        return f"<Column id={self.id} name={self.name!r} type={self.col_type!r}>"


class Issue(Base):
    """A single issue row. All user-facing fields live in IssueValue.

    Attributes:
        id: Primary key.
        source_file: Original import filename.
        source_sheet: Worksheet name (XLSX imports).
        source_row: 1-based row index in the source file.
        created_at: UTC creation timestamp.
        updated_at: UTC last-modified timestamp.
    """

    __tablename__ = "issues"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    source_file: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    source_sheet: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    source_row: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow, onupdate=_utcnow
    )

    # EAV values
    issue_values: Mapped[list["IssueValue"]] = relationship(
        "IssueValue", back_populates="issue", cascade="all, delete-orphan"
    )

    # Child entities (unchanged)
    source_record: Mapped[Optional["SourceRecord"]] = relationship(
        "SourceRecord", back_populates="issue", cascade="all, delete-orphan", uselist=False
    )
    links: Mapped[list["Link"]] = relationship(
        "Link", back_populates="issue", cascade="all, delete-orphan"
    )
    attachments: Mapped[list["Attachment"]] = relationship(
        "Attachment", back_populates="issue", cascade="all, delete-orphan"
    )
    decisions: Mapped[list["Decision"]] = relationship(
        "Decision", back_populates="issue", cascade="all, delete-orphan"
    )
    action_items: Mapped[list["ActionItem"]] = relationship(
        "ActionItem", back_populates="issue", cascade="all, delete-orphan"
    )

    @property
    def values(self) -> dict[str, str]:
        """Return {column_name: value} for all stored values."""
        return {iv.column.name: (iv.value or "") for iv in self.issue_values}

    def __repr__(self) -> str:  # pragma: no cover
        return f"<Issue id={self.id}>"


class IssueValue(Base):
    """One cell: the value of a single Column for a single Issue.

    Attributes:
        id: Primary key.
        issue_id: FK to parent Issue.
        column_id: FK to the Column registry entry.
        value: The cell text (may be markdown or an image path).
    """

    __tablename__ = "issue_values"
    __table_args__ = (UniqueConstraint("issue_id", "column_id", name="uq_issue_column"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    issue_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("issues.id", ondelete="CASCADE"), nullable=False
    )
    column_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("columns.id", ondelete="CASCADE"), nullable=False
    )
    value: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    issue: Mapped["Issue"] = relationship("Issue", back_populates="issue_values")
    column: Mapped["Column"] = relationship("Column", back_populates="issue_values", lazy="joined")

    def __repr__(self) -> str:  # pragma: no cover
        return f"<IssueValue issue={self.issue_id} col={self.column_id} val={self.value!r:.30}>"


class SourceRecord(Base):
    """Raw import metadata for an issue (audit trail)."""

    __tablename__ = "source_records"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    issue_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("issues.id", ondelete="CASCADE"), nullable=False, unique=True
    )
    source_file: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    source_sheet: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    source_row: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    raw_values_json: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    issue: Mapped["Issue"] = relationship("Issue", back_populates="source_record")

    def __repr__(self) -> str:  # pragma: no cover
        return f"<SourceRecord id={self.id} issue_id={self.issue_id}>"


class Link(Base):
    __tablename__ = "links"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    issue_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("issues.id", ondelete="CASCADE"), nullable=False
    )
    url: Mapped[str] = mapped_column(String(2000), nullable=False)
    label: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    link_type: Mapped[str] = mapped_column(String(50), nullable=False, default="reference")

    issue: Mapped["Issue"] = relationship("Issue", back_populates="links")


class Attachment(Base):
    __tablename__ = "attachments"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    issue_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("issues.id", ondelete="CASCADE"), nullable=False
    )
    filename: Mapped[str] = mapped_column(String(500), nullable=False)
    storage_path: Mapped[str] = mapped_column(String(1000), nullable=False)
    mime_type: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    caption: Mapped[Optional[str]] = mapped_column(String(1000), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow
    )

    issue: Mapped["Issue"] = relationship("Issue", back_populates="attachments")


class Decision(Base):
    __tablename__ = "decisions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    issue_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("issues.id", ondelete="CASCADE"), nullable=False
    )
    decision: Mapped[str] = mapped_column(Text, nullable=False)
    rationale: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    decided_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow
    )

    issue: Mapped["Issue"] = relationship("Issue", back_populates="decisions")


class ActionItem(Base):
    __tablename__ = "action_items"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    issue_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("issues.id", ondelete="CASCADE"), nullable=False
    )
    title: Mapped[str] = mapped_column(String(500), nullable=False)
    owner: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    status: Mapped[str] = mapped_column(String(50), nullable=False, default="open")
    due_date: Mapped[Optional[datetime]] = mapped_column(Date, nullable=True)

    issue: Mapped["Issue"] = relationship("Issue", back_populates="action_items")
