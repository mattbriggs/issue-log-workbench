"""EAV schema — columns, issues, issue_values, plus child entities.

Revision ID: 001
Revises:
Create Date: 2026-06-10
"""
from __future__ import annotations

from alembic import op
import sqlalchemy as sa

revision = "001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "columns",
        sa.Column("id", sa.Integer, primary_key=True, autoincrement=True),
        sa.Column("name", sa.String(500), nullable=False, unique=True),
        sa.Column("col_type", sa.String(20), nullable=False, default="text"),
        sa.Column("display_order", sa.Integer, nullable=False, default=0),
    )
    op.create_table(
        "issues",
        sa.Column("id", sa.Integer, primary_key=True, autoincrement=True),
        sa.Column("source_file", sa.String(500), nullable=True),
        sa.Column("source_sheet", sa.String(200), nullable=True),
        sa.Column("source_row", sa.Integer, nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_table(
        "issue_values",
        sa.Column("id", sa.Integer, primary_key=True, autoincrement=True),
        sa.Column("issue_id", sa.Integer, sa.ForeignKey("issues.id", ondelete="CASCADE"), nullable=False),
        sa.Column("column_id", sa.Integer, sa.ForeignKey("columns.id", ondelete="CASCADE"), nullable=False),
        sa.Column("value", sa.Text, nullable=True),
        sa.UniqueConstraint("issue_id", "column_id", name="uq_issue_column"),
    )
    op.create_table(
        "source_records",
        sa.Column("id", sa.Integer, primary_key=True, autoincrement=True),
        sa.Column("issue_id", sa.Integer, sa.ForeignKey("issues.id", ondelete="CASCADE"), nullable=False, unique=True),
        sa.Column("source_file", sa.String(500), nullable=True),
        sa.Column("source_sheet", sa.String(200), nullable=True),
        sa.Column("source_row", sa.Integer, nullable=True),
        sa.Column("raw_values_json", sa.Text, nullable=True),
    )
    op.create_table(
        "links",
        sa.Column("id", sa.Integer, primary_key=True, autoincrement=True),
        sa.Column("issue_id", sa.Integer, sa.ForeignKey("issues.id", ondelete="CASCADE"), nullable=False),
        sa.Column("url", sa.String(2000), nullable=False),
        sa.Column("label", sa.String(500), nullable=True),
        sa.Column("link_type", sa.String(50), nullable=False, default="reference"),
    )
    op.create_table(
        "attachments",
        sa.Column("id", sa.Integer, primary_key=True, autoincrement=True),
        sa.Column("issue_id", sa.Integer, sa.ForeignKey("issues.id", ondelete="CASCADE"), nullable=False),
        sa.Column("filename", sa.String(500), nullable=False),
        sa.Column("storage_path", sa.String(1000), nullable=False),
        sa.Column("mime_type", sa.String(200), nullable=True),
        sa.Column("caption", sa.String(1000), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_table(
        "decisions",
        sa.Column("id", sa.Integer, primary_key=True, autoincrement=True),
        sa.Column("issue_id", sa.Integer, sa.ForeignKey("issues.id", ondelete="CASCADE"), nullable=False),
        sa.Column("decision", sa.Text, nullable=False),
        sa.Column("rationale", sa.Text, nullable=True),
        sa.Column("decided_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_table(
        "action_items",
        sa.Column("id", sa.Integer, primary_key=True, autoincrement=True),
        sa.Column("issue_id", sa.Integer, sa.ForeignKey("issues.id", ondelete="CASCADE"), nullable=False),
        sa.Column("title", sa.String(500), nullable=False),
        sa.Column("owner", sa.String(200), nullable=True),
        sa.Column("status", sa.String(50), nullable=False, default="open"),
        sa.Column("due_date", sa.Date, nullable=True),
    )


def downgrade() -> None:
    op.drop_table("action_items")
    op.drop_table("decisions")
    op.drop_table("attachments")
    op.drop_table("links")
    op.drop_table("source_records")
    op.drop_table("issue_values")
    op.drop_table("issues")
    op.drop_table("columns")
