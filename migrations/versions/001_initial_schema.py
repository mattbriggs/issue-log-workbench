"""Initial database schema.

Revision ID: 001
Revises:
Create Date: 2026-06-09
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
        "issues",
        sa.Column("id", sa.Integer, primary_key=True, autoincrement=True),
        sa.Column("title", sa.String(500), nullable=False, default=""),
        sa.Column("category", sa.String(200), nullable=True),
        sa.Column("status", sa.String(50), nullable=False, default="imported"),
        sa.Column("priority", sa.String(50), nullable=False, default="unknown"),
        sa.Column("issue_type", sa.String(50), nullable=False, default="other"),
        sa.Column("description", sa.Text, nullable=True),
        sa.Column("example", sa.Text, nullable=True),
        sa.Column("comment", sa.Text, nullable=True),
        sa.Column("markdown_notes", sa.Text, nullable=True),
        sa.Column("source_file", sa.String(500), nullable=True),
        sa.Column("source_sheet", sa.String(200), nullable=True),
        sa.Column("source_row", sa.Integer, nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("resolved_at", sa.DateTime(timezone=True), nullable=True),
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
    op.drop_table("issues")
