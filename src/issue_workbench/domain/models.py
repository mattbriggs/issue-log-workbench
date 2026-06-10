"""SQLAlchemy 2.0 ORM models for Issue Log Workbench."""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Optional

from sqlalchemy import (
    Date,
    DateTime,
    ForeignKey,
    Integer,
    String,
    Text,
    func,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


def _utcnow() -> datetime:
    """Return the current UTC-aware datetime."""
    return datetime.now(timezone.utc)


class Base(DeclarativeBase):
    """Declarative base for all ORM models."""


class Issue(Base):
    """ORM model representing a single normalised issue.

    Attributes:
        id: Auto-increment primary key.
        title: Short summary of the issue.
        category: Functional area or module the issue belongs to.
        status: Current lifecycle status (see IssueStatus enum).
        priority: Urgency/importance rating (see Priority enum).
        issue_type: Classification of the issue (see IssueType enum).
        description: Detailed description of the issue.
        example: Concrete example or reproduction steps.
        comment: Additional commentary from the reviewer.
        markdown_notes: Extended notes in Markdown format.
        source_file: Original import filename.
        source_sheet: Worksheet name inside the source file (XLSX only).
        source_row: 1-based row index in the source file.
        created_at: UTC timestamp when the record was created.
        updated_at: UTC timestamp of the most recent update.
        resolved_at: UTC timestamp when the issue was resolved (nullable).
    """

    __tablename__ = "issues"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    title: Mapped[str] = mapped_column(String(500), nullable=False, default="")
    category: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    status: Mapped[str] = mapped_column(String(50), nullable=False, default="imported")
    priority: Mapped[str] = mapped_column(String(50), nullable=False, default="unknown")
    issue_type: Mapped[str] = mapped_column(String(50), nullable=False, default="other")
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    example: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    comment: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    markdown_notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    source_file: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    source_sheet: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    source_row: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow, onupdate=_utcnow
    )
    resolved_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)

    # Relationships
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

    def __repr__(self) -> str:  # pragma: no cover
        return f"<Issue id={self.id} title={self.title!r} status={self.status!r}>"


class SourceRecord(Base):
    """ORM model storing the raw import metadata for an issue.

    Attributes:
        id: Auto-increment primary key.
        issue_id: FK to the parent Issue.
        source_file: Path / name of the original import file.
        source_sheet: Worksheet name (XLSX) or None for CSV.
        source_row: 1-based row number in the source file.
        raw_values_json: JSON-serialised dict of the original row values.
    """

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
        return f"<SourceRecord id={self.id} issue_id={self.issue_id} row={self.source_row}>"


class Link(Base):
    """ORM model for a URL or reference link attached to an issue.

    Attributes:
        id: Auto-increment primary key.
        issue_id: FK to the parent Issue.
        url: The URL or identifier being linked.
        label: Human-readable label for the link.
        link_type: Relationship type (see LinkType enum).
    """

    __tablename__ = "links"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    issue_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("issues.id", ondelete="CASCADE"), nullable=False
    )
    url: Mapped[str] = mapped_column(String(2000), nullable=False)
    label: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    link_type: Mapped[str] = mapped_column(String(50), nullable=False, default="reference")

    issue: Mapped["Issue"] = relationship("Issue", back_populates="links")

    def __repr__(self) -> str:  # pragma: no cover
        return f"<Link id={self.id} issue_id={self.issue_id} url={self.url!r}>"


class Attachment(Base):
    """ORM model for a file attachment linked to an issue.

    Attributes:
        id: Auto-increment primary key.
        issue_id: FK to the parent Issue.
        filename: Original client-provided filename.
        storage_path: Relative path within the attachments directory.
        mime_type: Detected MIME type of the file.
        caption: Optional user-provided caption.
        created_at: UTC timestamp when the attachment was uploaded.
    """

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

    def __repr__(self) -> str:  # pragma: no cover
        return f"<Attachment id={self.id} filename={self.filename!r}>"


class Decision(Base):
    """ORM model for a decision record associated with an issue.

    Attributes:
        id: Auto-increment primary key.
        issue_id: FK to the parent Issue.
        decision: The decision that was made.
        rationale: Reasoning or context behind the decision.
        decided_at: UTC timestamp when the decision was recorded.
    """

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

    def __repr__(self) -> str:  # pragma: no cover
        return f"<Decision id={self.id} issue_id={self.issue_id}>"


class ActionItem(Base):
    """ORM model for a next-action item linked to an issue.

    Attributes:
        id: Auto-increment primary key.
        issue_id: FK to the parent Issue.
        title: Short description of the action to be taken.
        owner: Person or team responsible for this action.
        status: Current status of the action (see ActionStatus enum).
        due_date: Optional target completion date.
    """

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

    def __repr__(self) -> str:  # pragma: no cover
        return f"<ActionItem id={self.id} title={self.title!r} status={self.status!r}>"
