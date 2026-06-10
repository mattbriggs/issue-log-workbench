"""Pydantic v2 schemas for Issue Log Workbench — EAV schema."""
from __future__ import annotations

from datetime import date, datetime
from typing import Any, Optional

from pydantic import BaseModel, ConfigDict, Field

from issue_workbench.domain.enums import ActionStatus, LinkType


# ---------------------------------------------------------------------------
# Column schemas
# ---------------------------------------------------------------------------


class ColumnRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    col_type: str  # "text" | "markdown" | "image"
    display_order: int


class ColumnUpdate(BaseModel):
    col_type: Optional[str] = None
    display_order: Optional[int] = None


# ---------------------------------------------------------------------------
# Issue schemas  (EAV — all user data in values dict)
# ---------------------------------------------------------------------------


class IssueRead(BaseModel):
    """Issue read schema. values dict holds all user-facing cell data."""

    id: int
    source_file: Optional[str] = None
    source_sheet: Optional[str] = None
    source_row: Optional[int] = None
    created_at: datetime
    updated_at: datetime
    values: dict[str, str] = Field(default_factory=dict)
    links: list["LinkRead"] = Field(default_factory=list)
    attachments: list["AttachmentRead"] = Field(default_factory=list)
    decisions: list["DecisionRead"] = Field(default_factory=list)
    action_items: list["ActionItemRead"] = Field(default_factory=list)


class IssueUpdate(BaseModel):
    """Partial update — carries arbitrary column_name→value pairs as extra fields."""

    model_config = ConfigDict(extra="allow")


class IssueCreate(BaseModel):
    """Create a new issue with optional provenance and arbitrary values as extras."""

    model_config = ConfigDict(extra="allow")

    source_file: Optional[str] = None
    source_sheet: Optional[str] = None
    source_row: Optional[int] = None


# ---------------------------------------------------------------------------
# Link schemas
# ---------------------------------------------------------------------------


class LinkBase(BaseModel):
    url: str = Field(max_length=2000)
    label: Optional[str] = Field(default=None, max_length=500)
    link_type: LinkType = LinkType.REFERENCE


class LinkCreate(LinkBase):
    pass


class LinkUpdate(BaseModel):
    url: Optional[str] = Field(default=None, max_length=2000)
    label: Optional[str] = Field(default=None, max_length=500)
    link_type: Optional[LinkType] = None


class LinkRead(LinkBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    issue_id: int


# ---------------------------------------------------------------------------
# Attachment schemas
# ---------------------------------------------------------------------------


class AttachmentBase(BaseModel):
    filename: str = Field(max_length=500)
    mime_type: Optional[str] = Field(default=None, max_length=200)
    caption: Optional[str] = Field(default=None, max_length=1000)


class AttachmentCreate(AttachmentBase):
    storage_path: str = Field(max_length=1000)


class AttachmentUpdate(BaseModel):
    caption: Optional[str] = Field(default=None, max_length=1000)


class AttachmentRead(AttachmentBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    issue_id: int
    created_at: datetime


# ---------------------------------------------------------------------------
# Decision schemas
# ---------------------------------------------------------------------------


class DecisionBase(BaseModel):
    decision: str
    rationale: Optional[str] = None


class DecisionCreate(DecisionBase):
    pass


class DecisionUpdate(BaseModel):
    decision: Optional[str] = None
    rationale: Optional[str] = None


class DecisionRead(DecisionBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    issue_id: int
    decided_at: datetime


# ---------------------------------------------------------------------------
# ActionItem schemas
# ---------------------------------------------------------------------------


class ActionItemBase(BaseModel):
    title: str = Field(max_length=500)
    owner: Optional[str] = Field(default=None, max_length=200)
    status: ActionStatus = ActionStatus.OPEN
    due_date: Optional[date] = None


class ActionItemCreate(ActionItemBase):
    pass


class ActionItemUpdate(BaseModel):
    title: Optional[str] = Field(default=None, max_length=500)
    owner: Optional[str] = Field(default=None, max_length=200)
    status: Optional[ActionStatus] = None
    due_date: Optional[date] = None


class ActionItemRead(ActionItemBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    issue_id: int


# ---------------------------------------------------------------------------
# Import schemas
# ---------------------------------------------------------------------------


class RowValidationError(BaseModel):
    row: int
    field: Optional[str] = None
    message: str


class ImportOptions(BaseModel):
    filename: str = ""
    sheet_name: Optional[str] = None
    column_map: dict[str, str] = Field(default_factory=dict)
    preview: bool = False


class ImportResult(BaseModel):
    created_count: int = 0
    skipped_count: int = 0
    warnings: list[str] = Field(default_factory=list)
    row_errors: list[RowValidationError] = Field(default_factory=list)
    preview: bool = False


# ---------------------------------------------------------------------------
# Dashboard schemas
# ---------------------------------------------------------------------------


class DashboardSummary(BaseModel):
    total: int = 0
    by_status: dict[str, int] = Field(default_factory=dict)
    by_category: dict[str, int] = Field(default_factory=dict)
    by_type: dict[str, int] = Field(default_factory=dict)
    recently_updated: list[IssueRead] = Field(default_factory=list)


# ---------------------------------------------------------------------------
# List / query params
# ---------------------------------------------------------------------------


class IssueListParams(BaseModel):
    search: Optional[str] = None
    filter_col: Optional[str] = None
    filter_val: Optional[str] = None
    sort_by: str = "updated_at"
    sort_dir: str = "desc"
    page: int = Field(default=1, ge=1)
    page_size: int = Field(default=50, ge=1, le=500)


class IssueListResponse(BaseModel):
    items: list[IssueRead]
    total: int
    page: int = 1
    page_size: int = 50


# ---------------------------------------------------------------------------
# API request/response helpers
# ---------------------------------------------------------------------------


class TransitionRequest(BaseModel):
    status: str


class ErrorDetail(BaseModel):
    code: str
    message: str
    details: Optional[Any] = None
