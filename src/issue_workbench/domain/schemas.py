"""Pydantic v2 schemas for Issue Log Workbench."""
from __future__ import annotations

from datetime import date, datetime
from typing import Any, Optional

from pydantic import BaseModel, ConfigDict, Field

from issue_workbench.domain.enums import ActionStatus, IssueStatus, IssueType, LinkType, Priority


# ---------------------------------------------------------------------------
# Issue schemas
# ---------------------------------------------------------------------------


class IssueBase(BaseModel):
    """Shared fields for Issue create and update operations.

    Attributes:
        title: Short summary of the issue.
        category: Functional area or module.
        status: Current lifecycle status.
        priority: Urgency/importance rating.
        issue_type: Classification type.
        description: Detailed description.
        example: Concrete example or reproduction steps.
        comment: Reviewer commentary.
        markdown_notes: Extended notes in Markdown.
        source_file: Original import filename.
        source_sheet: Worksheet name from XLSX import.
        source_row: Row index in the source file.
    """

    title: str = Field(default="", max_length=500)
    category: Optional[str] = Field(default=None, max_length=200)
    status: IssueStatus = IssueStatus.IMPORTED
    priority: Priority = Priority.UNKNOWN
    issue_type: IssueType = IssueType.OTHER
    description: Optional[str] = None
    example: Optional[str] = None
    comment: Optional[str] = None
    markdown_notes: Optional[str] = None
    source_file: Optional[str] = None
    source_sheet: Optional[str] = None
    source_row: Optional[int] = None


class IssueCreate(IssueBase):
    """Schema for creating a new Issue."""


class IssueUpdate(BaseModel):
    """Schema for partially updating an Issue — all fields are optional.

    Attributes:
        title: Short summary of the issue.
        category: Functional area or module.
        status: Current lifecycle status.
        priority: Urgency/importance rating.
        issue_type: Classification type.
        description: Detailed description.
        example: Concrete example or reproduction steps.
        comment: Reviewer commentary.
        markdown_notes: Extended notes in Markdown.
    """

    title: Optional[str] = Field(default=None, max_length=500)
    category: Optional[str] = Field(default=None, max_length=200)
    status: Optional[IssueStatus] = None
    priority: Optional[Priority] = None
    issue_type: Optional[IssueType] = None
    description: Optional[str] = None
    example: Optional[str] = None
    comment: Optional[str] = None
    markdown_notes: Optional[str] = None


class IssueRead(IssueBase):
    """Schema for reading an Issue from the database, including server-set fields.

    Attributes:
        id: Database primary key.
        created_at: UTC creation timestamp.
        updated_at: UTC last-modified timestamp.
        resolved_at: UTC timestamp when resolved (nullable).
    """

    model_config = ConfigDict(from_attributes=True)

    id: int
    created_at: datetime
    updated_at: datetime
    resolved_at: Optional[datetime] = None


# ---------------------------------------------------------------------------
# Link schemas
# ---------------------------------------------------------------------------


class LinkBase(BaseModel):
    """Shared fields for Link create/update.

    Attributes:
        url: The URL or identifier being linked.
        label: Human-readable display label.
        link_type: Relationship type.
    """

    url: str = Field(max_length=2000)
    label: Optional[str] = Field(default=None, max_length=500)
    link_type: LinkType = LinkType.REFERENCE


class LinkCreate(LinkBase):
    """Schema for creating a new Link."""


class LinkUpdate(BaseModel):
    """Schema for partially updating a Link.

    Attributes:
        url: The URL or identifier.
        label: Human-readable display label.
        link_type: Relationship type.
    """

    url: Optional[str] = Field(default=None, max_length=2000)
    label: Optional[str] = Field(default=None, max_length=500)
    link_type: Optional[LinkType] = None


class LinkRead(LinkBase):
    """Schema for reading a Link from the database.

    Attributes:
        id: Database primary key.
        issue_id: Parent issue identifier.
    """

    model_config = ConfigDict(from_attributes=True)

    id: int
    issue_id: int


# ---------------------------------------------------------------------------
# Attachment schemas
# ---------------------------------------------------------------------------


class AttachmentBase(BaseModel):
    """Shared fields for Attachment schemas.

    Attributes:
        filename: Original client-provided filename.
        mime_type: Detected MIME type.
        caption: Optional user caption.
    """

    filename: str = Field(max_length=500)
    mime_type: Optional[str] = Field(default=None, max_length=200)
    caption: Optional[str] = Field(default=None, max_length=1000)


class AttachmentCreate(AttachmentBase):
    """Schema for creating a new Attachment record.

    Attributes:
        storage_path: Relative storage path within the attachments directory.
    """

    storage_path: str = Field(max_length=1000)


class AttachmentUpdate(BaseModel):
    """Schema for partially updating an Attachment.

    Attributes:
        caption: New caption text.
    """

    caption: Optional[str] = Field(default=None, max_length=1000)


class AttachmentRead(AttachmentBase):
    """Schema for reading an Attachment from the database.

    Attributes:
        id: Database primary key.
        issue_id: Parent issue identifier.
        created_at: UTC upload timestamp.
    """

    model_config = ConfigDict(from_attributes=True)

    id: int
    issue_id: int
    created_at: datetime
    # storage_path intentionally NOT exposed to prevent host-path leakage


# ---------------------------------------------------------------------------
# Decision schemas
# ---------------------------------------------------------------------------


class DecisionBase(BaseModel):
    """Shared fields for Decision schemas.

    Attributes:
        decision: The decision text.
        rationale: Reasoning behind the decision.
    """

    decision: str
    rationale: Optional[str] = None


class DecisionCreate(DecisionBase):
    """Schema for creating a new Decision."""


class DecisionUpdate(BaseModel):
    """Schema for partially updating a Decision.

    Attributes:
        decision: Updated decision text.
        rationale: Updated rationale.
    """

    decision: Optional[str] = None
    rationale: Optional[str] = None


class DecisionRead(DecisionBase):
    """Schema for reading a Decision from the database.

    Attributes:
        id: Database primary key.
        issue_id: Parent issue identifier.
        decided_at: UTC timestamp of the decision.
    """

    model_config = ConfigDict(from_attributes=True)

    id: int
    issue_id: int
    decided_at: datetime


# ---------------------------------------------------------------------------
# ActionItem schemas
# ---------------------------------------------------------------------------


class ActionItemBase(BaseModel):
    """Shared fields for ActionItem schemas.

    Attributes:
        title: Short description of the action.
        owner: Responsible person or team.
        status: Current action status.
        due_date: Optional target completion date.
    """

    title: str = Field(max_length=500)
    owner: Optional[str] = Field(default=None, max_length=200)
    status: ActionStatus = ActionStatus.OPEN
    due_date: Optional[date] = None


class ActionItemCreate(ActionItemBase):
    """Schema for creating a new ActionItem."""


class ActionItemUpdate(BaseModel):
    """Schema for partially updating an ActionItem.

    Attributes:
        title: Updated action description.
        owner: Updated owner.
        status: Updated status.
        due_date: Updated due date.
    """

    title: Optional[str] = Field(default=None, max_length=500)
    owner: Optional[str] = Field(default=None, max_length=200)
    status: Optional[ActionStatus] = None
    due_date: Optional[date] = None


class ActionItemRead(ActionItemBase):
    """Schema for reading an ActionItem from the database.

    Attributes:
        id: Database primary key.
        issue_id: Parent issue identifier.
    """

    model_config = ConfigDict(from_attributes=True)

    id: int
    issue_id: int


# ---------------------------------------------------------------------------
# Import schemas
# ---------------------------------------------------------------------------


class RowValidationError(BaseModel):
    """Per-row validation error during import.

    Attributes:
        row: 1-based source row index.
        field: The field name that failed, if applicable.
        message: Human-readable error description.
    """

    row: int
    field: Optional[str] = None
    message: str


class ImportOptions(BaseModel):
    """Options controlling how a spreadsheet file is imported.

    Attributes:
        filename: Original filename of the uploaded file.
        sheet_name: Worksheet name to import (XLSX only; None → first sheet).
        column_map: Mapping from source column header to canonical field name.
        preview: If True, parse and validate but do not persist.
    """

    filename: str = ""
    sheet_name: Optional[str] = None
    column_map: dict[str, str] = Field(default_factory=dict)
    preview: bool = False  # If True, parse and validate but do not persist


class ImportResult(BaseModel):
    """Summary result returned after importing a spreadsheet file.

    Attributes:
        created_count: Number of Issue records successfully created.
        skipped_count: Number of rows that were skipped (empty, invalid, etc.).
        warnings: List of human-readable warning messages.
        row_errors: Per-row validation errors.
        preview: True when called with preview=True; no records committed.
    """

    created_count: int = 0
    skipped_count: int = 0
    warnings: list[str] = Field(default_factory=list)
    row_errors: list[RowValidationError] = Field(default_factory=list)
    preview: bool = False  # True when called with preview=True; no records committed


# ---------------------------------------------------------------------------
# Dashboard schemas
# ---------------------------------------------------------------------------


class DashboardSummary(BaseModel):
    """Aggregated summary data for the dashboard view.

    Attributes:
        total: Total number of issues in the database.
        by_status: Issue counts keyed by status value.
        by_category: Issue counts keyed by category string.
        by_type: Issue counts keyed by issue_type value.
        recently_updated: The 10 most recently updated issues.
    """

    total: int = 0
    by_status: dict[str, int] = Field(default_factory=dict)
    by_category: dict[str, int] = Field(default_factory=dict)
    by_type: dict[str, int] = Field(default_factory=dict)
    recently_updated: list[IssueRead] = Field(default_factory=list)


# ---------------------------------------------------------------------------
# List / query params schema
# ---------------------------------------------------------------------------


class IssueListParams(BaseModel):
    """Query parameters for filtering and paginating the issue list.

    Attributes:
        status: Filter by IssueStatus value.
        category: Filter by category string (exact match).
        priority: Filter by Priority value.
        issue_type: Filter by IssueType value.
        search: Free-text search across title and description.
        sort_by: Column name to sort by.
        sort_dir: Sort direction, 'asc' or 'desc'.
        page: 1-based page number.
        page_size: Number of results per page.
    """

    status: Optional[IssueStatus] = None
    category: Optional[str] = None
    priority: Optional[Priority] = None
    issue_type: Optional[IssueType] = None
    search: Optional[str] = None
    sort_by: str = "updated_at"
    sort_dir: str = "desc"
    page: int = Field(default=1, ge=1)
    page_size: int = Field(default=50, ge=1, le=500)


# ---------------------------------------------------------------------------
# API response / request schemas
# ---------------------------------------------------------------------------


class IssueListResponse(BaseModel):
    """Paginated response wrapper for issue list queries.

    Attributes:
        items: Page of IssueRead results.
        total: Total matching record count (before pagination).
        page: Current page number.
        page_size: Items per page.
    """

    items: list[IssueRead]
    total: int
    page: int = 1
    page_size: int = 50


class TransitionRequest(BaseModel):
    """Request body for a status transition endpoint.

    Attributes:
        status: The target IssueStatus to transition to.
    """

    status: IssueStatus


class ErrorDetail(BaseModel):
    """Standardised API error payload.

    Attributes:
        code: Machine-readable error code string.
        message: Human-readable error message.
        details: Optional structured extra info (e.g. validation errors).
    """

    code: str
    message: str
    details: Optional[Any] = None
