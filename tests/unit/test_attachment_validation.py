"""Unit tests for AttachmentService validation logic."""
from __future__ import annotations
import pytest
from pathlib import Path
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from issue_workbench.domain.models import Base, Issue
from issue_workbench.infrastructure.repositories import (
    SQLAlchemyAttachmentRepository,
    SQLAlchemyIssueRepository,
)
from issue_workbench.services.attachment_service import AttachmentService
from issue_workbench.domain.enums import IssueStatus, Priority, IssueType


@pytest.fixture
def svc_and_issue(tmp_path):
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(engine)
    Session = sessionmaker(bind=engine)
    session = Session()
    attach_dir = tmp_path / "attachments"
    attach_dir.mkdir()
    # Create a parent issue
    issue = Issue(title="Parent", status=IssueStatus.IMPORTED.value,
                  priority=Priority.UNKNOWN.value, issue_type=IssueType.OTHER.value)
    session.add(issue)
    session.commit()
    session.refresh(issue)
    repo = SQLAlchemyAttachmentRepository(session)
    svc = AttachmentService(repo=repo, attachments_dir=attach_dir)
    return svc, issue.id, attach_dir


class TestZeroByteUpload:
    def test_zero_byte_raises(self, svc_and_issue):
        svc, issue_id, _ = svc_and_issue
        with pytest.raises(ValueError, match="empty"):
            svc.save_attachment(issue_id, "file.txt", b"")


class TestFileSizeLimit:
    def test_exceeds_limit_raises(self, svc_and_issue, monkeypatch):
        svc, issue_id, _ = svc_and_issue
        monkeypatch.setattr("issue_workbench.config.settings.max_attachment_bytes", 10)
        with pytest.raises(ValueError, match="exceeds maximum"):
            svc.save_attachment(issue_id, "big.txt", b"x" * 11)

    def test_at_limit_ok(self, svc_and_issue, monkeypatch):
        svc, issue_id, _ = svc_and_issue
        monkeypatch.setattr("issue_workbench.config.settings.max_attachment_bytes", 10)
        a = svc.save_attachment(issue_id, "ok.txt", b"x" * 10)
        assert a.id is not None


class TestMimeTypeValidation:
    def test_disallowed_mime_raises(self, svc_and_issue, monkeypatch):
        svc, issue_id, _ = svc_and_issue
        monkeypatch.setattr("issue_workbench.config.settings.allowed_mime_prefixes", ["image/"])
        with pytest.raises(ValueError, match="not permitted"):
            svc.save_attachment(issue_id, "script.py", b"print('hi')")

    def test_allowed_mime_passes(self, svc_and_issue, monkeypatch):
        svc, issue_id, _ = svc_and_issue
        monkeypatch.setattr("issue_workbench.config.settings.allowed_mime_prefixes", ["text/"])
        a = svc.save_attachment(issue_id, "readme.txt", b"hello")
        assert a.id is not None

    def test_empty_allowed_prefixes_allows_all(self, svc_and_issue):
        svc, issue_id, _ = svc_and_issue
        # default: no restriction
        a = svc.save_attachment(issue_id, "data.csv", b"a,b\n1,2")
        assert a.id is not None


class TestNullByteFilename:
    def test_null_byte_in_filename_raises(self, svc_and_issue):
        svc, issue_id, _ = svc_and_issue
        with pytest.raises(ValueError, match="null bytes"):
            svc.save_attachment(issue_id, "file\x00name.txt", b"data")


class TestDuplicateFilename:
    def test_duplicate_gets_unique_name(self, svc_and_issue):
        svc, issue_id, attach_dir = svc_and_issue
        a1 = svc.save_attachment(issue_id, "report.csv", b"a,b")
        a2 = svc.save_attachment(issue_id, "report.csv", b"c,d")
        assert a1.filename != a2.filename
        assert a2.filename.startswith("report_1")


class TestRelativeStoragePath:
    def test_storage_path_is_relative(self, svc_and_issue):
        svc, issue_id, attach_dir = svc_and_issue
        a = svc.save_attachment(issue_id, "notes.txt", b"text")
        assert not Path(a.storage_path).is_absolute()
        assert a.storage_path.startswith(f"issue_{issue_id}/")


class TestPathTraversalGuard:
    def test_sanitize_strips_traversal(self):
        result = AttachmentService._sanitize_filename("../../etc/passwd")
        assert "/" not in result
        assert "\\" not in result
        assert result == "passwd"

    def test_sanitize_null_bytes(self):
        result = AttachmentService._sanitize_filename("file\x00name.txt")
        assert "\x00" not in result
