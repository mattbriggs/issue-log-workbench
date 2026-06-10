"""Attachment service — save, retrieve, and delete file attachments."""
from __future__ import annotations

import logging
import mimetypes
import os
from pathlib import Path

from issue_workbench.domain.models import Attachment
from issue_workbench.domain.repositories import AbstractAttachmentRepository

logger = logging.getLogger(__name__)


class AttachmentService:
    """Service for managing file attachments linked to issues.

    Attributes:
        repo: Repository for Attachment persistence.
        attachments_dir: Root directory where attachment files are stored.
    """

    def __init__(
        self, repo: AbstractAttachmentRepository, attachments_dir: Path
    ) -> None:
        """Initialise the attachment service.

        Args:
            repo: Attachment repository implementation.
            attachments_dir: Root directory for stored files.
        """
        self.repo = repo
        self.attachments_dir = attachments_dir

    def _validate_upload(self, filename: str, data: bytes) -> None:
        """Validate an upload before saving.

        Args:
            filename: The sanitised filename.
            data: Raw file bytes.

        Raises:
            ValueError: If validation fails.
        """
        from issue_workbench.config import settings
        if len(data) == 0:
            raise ValueError("Uploaded file is empty (zero bytes).")
        if len(data) > settings.max_attachment_bytes:
            limit_mb = settings.max_attachment_bytes / (1024 * 1024)
            raise ValueError(
                f"File exceeds maximum size of {limit_mb:.0f} MB "
                f"({len(data)} bytes uploaded)."
            )
        mime_type, _ = mimetypes.guess_type(filename)
        if settings.allowed_mime_prefixes and mime_type:
            if not any(mime_type.startswith(p) for p in settings.allowed_mime_prefixes):
                raise ValueError(
                    f"File type {mime_type!r} is not permitted. "
                    f"Allowed prefixes: {settings.allowed_mime_prefixes}"
                )

    def save_attachment(
        self,
        issue_id: int,
        filename: str,
        data: bytes,
        caption: str = "",
    ) -> Attachment:
        """Save an uploaded file and create an Attachment record.

        Sanitises the filename (FR-SR-003), validates upload constraints,
        detects MIME type via mimetypes, writes bytes to the attachments
        directory using a relative path, and persists metadata.

        Args:
            issue_id: The parent issue's local identifier.
            filename: The original client-provided filename.
            data: Raw file bytes.
            caption: Optional user caption.

        Returns:
            The persisted Attachment record.

        Raises:
            ValueError: If the upload fails validation.
        """
        # Check null bytes in original filename before sanitization
        if "\x00" in filename:
            raise ValueError("Filename contains null bytes.")

        safe_name = self._sanitize_filename(filename)

        # Validate upload constraints (size, MIME type)
        self._validate_upload(safe_name, data)

        relative_path = f"issue_{issue_id}/{safe_name}"

        # Resolve uniqueness against relative paths already in DB
        existing = {a.storage_path for a in self.repo.list_for_issue(issue_id)}
        counter = 1
        stem = Path(safe_name).stem
        suffix_ext = Path(safe_name).suffix
        while relative_path in existing:
            safe_name = f"{stem}_{counter}{suffix_ext}"
            relative_path = f"issue_{issue_id}/{safe_name}"
            counter += 1

        dest_path = self.attachments_dir / relative_path
        dest_path.parent.mkdir(parents=True, exist_ok=True)
        dest_path.write_bytes(data)

        logger.info(
            "Saved attachment for Issue id=%s at %s (%d bytes)",
            issue_id,
            relative_path,
            len(data),
        )

        mime_type, _ = mimetypes.guess_type(safe_name)

        attachment = Attachment(
            issue_id=issue_id,
            filename=safe_name,
            storage_path=relative_path,
            mime_type=mime_type,
            caption=caption or None,
        )
        return self.repo.save(attachment)

    def delete_attachment(self, attachment_id: int) -> bool:
        """Remove an attachment record and its stored file.

        Args:
            attachment_id: The attachment to remove.

        Returns:
            True if deleted, False if not found.
        """
        attachment = self.repo.get_by_id(attachment_id)
        if attachment is None:
            logger.debug("Attachment id=%s not found for deletion", attachment_id)
            return False

        # Resolve absolute path safely and guard against path traversal
        abs_path = (self.attachments_dir / attachment.storage_path).resolve()
        if not str(abs_path).startswith(str(self.attachments_dir.resolve())):
            logger.error(
                "Path traversal attempt blocked: %s", attachment.storage_path
            )
            return self.repo.delete(attachment_id)  # remove record, don't touch FS

        if abs_path.exists():
            abs_path.unlink()
            logger.info("Deleted attachment file at %s", abs_path)
        else:
            logger.warning(
                "Attachment file not found on disk: %s", abs_path
            )

        return self.repo.delete(attachment_id)

    def list_for_issue(self, issue_id: int) -> list[Attachment]:
        """Return all attachments for the given issue.

        Args:
            issue_id: The parent issue identifier.

        Returns:
            List of Attachment records.
        """
        return self.repo.list_for_issue(issue_id)

    @staticmethod
    def _sanitize_filename(name: str) -> str:
        """Strip directory components and replace unsafe characters.

        Removes any path components so that the filename is safe to use as a
        filesystem name. Strips null bytes, replaces spaces with underscores,
        strips leading dots, and limits length to 255 chars.

        Args:
            name: The original (potentially unsafe) filename string.

        Returns:
            A sanitised filename string suitable for use on the filesystem.
        """
        # Strip null bytes
        name = name.replace("\x00", "")
        # Strip directory traversal components
        basename = os.path.basename(name)
        # Limit length to 255 chars
        basename = basename[:255]
        # Replace spaces with underscores
        basename = basename.replace(" ", "_")
        # Strip leading dots to prevent hidden files
        basename = basename.lstrip(".")
        # If empty after stripping, use a fallback name
        if not basename:
            basename = "attachment"
        return basename
