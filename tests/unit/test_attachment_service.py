"""Unit tests for AttachmentService."""
from __future__ import annotations

from pathlib import Path

import pytest

from issue_workbench.infrastructure.repositories import SQLAlchemyAttachmentRepository
from issue_workbench.services.attachment_service import AttachmentService


def make_service(db_session, tmp_path: Path) -> AttachmentService:
    """Build an AttachmentService using an in-memory session and a temp directory."""
    repo = SQLAlchemyAttachmentRepository(db_session)
    return AttachmentService(repo=repo, attachments_dir=tmp_path / "attachments")


class TestSanitizeFilename:
    """Tests for AttachmentService._sanitize_filename()."""

    def test_sanitize_filename_strips_paths(self):
        """Filenames with directory components should be stripped to the basename."""
        assert AttachmentService._sanitize_filename("../../etc/passwd") == "passwd"
        assert AttachmentService._sanitize_filename("/absolute/path/file.txt") == "file.txt"

    def test_sanitize_filename_replaces_spaces(self):
        """Spaces in filenames should be replaced with underscores."""
        assert AttachmentService._sanitize_filename("my file name.pdf") == "my_file_name.pdf"

    def test_sanitize_filename_strips_leading_dots(self):
        """Leading dots should be removed to prevent hidden files."""
        result = AttachmentService._sanitize_filename(".hidden_file.txt")
        assert not result.startswith(".")

    def test_sanitize_empty_filename_returns_fallback(self):
        """An empty string should produce the 'attachment' fallback name."""
        assert AttachmentService._sanitize_filename("") == "attachment"

    def test_sanitize_filename_preserves_extension(self):
        """File extensions should be preserved after sanitisation."""
        result = AttachmentService._sanitize_filename("report.xlsx")
        assert result.endswith(".xlsx")


class TestAttachmentService:
    """Integration tests for AttachmentService with in-memory DB."""

    def test_save_attachment_writes_file(self, db_session, tmp_path):
        """save_attachment() should write the file bytes to disk."""
        svc = make_service(db_session, tmp_path)
        attachment = svc.save_attachment(
            issue_id=1, filename="test.txt", data=b"hello world"
        )
        # storage_path is relative; resolve against attachments_dir
        abs_path = svc.attachments_dir / attachment.storage_path
        assert abs_path.exists()
        assert abs_path.read_bytes() == b"hello world"

    def test_save_attachment_creates_record(self, db_session, tmp_path):
        """save_attachment() should persist and return an Attachment with an id."""
        svc = make_service(db_session, tmp_path)
        attachment = svc.save_attachment(
            issue_id=1, filename="report.pdf", data=b"%PDF-1.4", caption="Q1 Report"
        )
        assert attachment.id is not None
        assert attachment.issue_id == 1
        assert attachment.filename == "report.pdf"
        assert attachment.caption == "Q1 Report"

    def test_save_attachment_sanitises_filename(self, db_session, tmp_path):
        """save_attachment() should sanitise the filename before saving."""
        svc = make_service(db_session, tmp_path)
        attachment = svc.save_attachment(
            issue_id=1, filename="bad file name.txt", data=b"data"
        )
        assert " " not in attachment.filename

    def test_delete_attachment_removes_file(self, db_session, tmp_path):
        """delete_attachment() should remove the stored file from disk."""
        svc = make_service(db_session, tmp_path)
        attachment = svc.save_attachment(
            issue_id=1, filename="removeme.txt", data=b"to be deleted"
        )
        # storage_path is relative; resolve against attachments_dir
        file_path = svc.attachments_dir / attachment.storage_path
        assert file_path.exists()
        result = svc.delete_attachment(attachment.id)
        assert result is True
        assert not file_path.exists()

    def test_delete_nonexistent_returns_false(self, db_session, tmp_path):
        """delete_attachment() should return False for a non-existent id."""
        svc = make_service(db_session, tmp_path)
        assert svc.delete_attachment(99999) is False

    def test_mime_type_detected_for_png(self, db_session, tmp_path):
        """save_attachment() should detect the correct MIME type for PNG files."""
        # PNG magic bytes
        png_header = (
            b"\x89PNG\r\n\x1a\n"
            + b"\x00" * 100
        )
        svc = make_service(db_session, tmp_path)
        attachment = svc.save_attachment(
            issue_id=1, filename="image.png", data=png_header
        )
        assert attachment.mime_type == "image/png"

    def test_list_for_issue(self, db_session, tmp_path):
        """list_for_issue() should return all attachments for a given issue."""
        svc = make_service(db_session, tmp_path)
        svc.save_attachment(issue_id=1, filename="a.txt", data=b"a")
        svc.save_attachment(issue_id=1, filename="b.txt", data=b"b")
        svc.save_attachment(issue_id=2, filename="c.txt", data=b"c")
        results = svc.list_for_issue(1)
        assert len(results) == 2
