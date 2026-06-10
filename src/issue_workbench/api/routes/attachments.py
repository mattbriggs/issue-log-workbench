"""FastAPI router for issue attachment operations."""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, UploadFile, status

from issue_workbench.api.dependencies import get_attachment_service, get_issue_service
from issue_workbench.api.routes.issues import _require_issue
from issue_workbench.domain.schemas import AttachmentRead
from issue_workbench.services.attachment_service import AttachmentService
from issue_workbench.services.issue_service import IssueService

router = APIRouter(prefix="/api/issues/{issue_id}/attachments", tags=["attachments"])


@router.get("/", response_model=list[AttachmentRead])
def list_attachments(
    issue_id: int,
    service: AttachmentService = Depends(get_attachment_service),
    issue_service: IssueService = Depends(get_issue_service),
) -> list[AttachmentRead]:
    """List all attachments for an issue.

    Args:
        issue_id: The parent issue's primary key.
        service: Injected AttachmentService.
        issue_service: Injected IssueService for parent existence check.

    Returns:
        List of AttachmentRead schemas.

    Raises:
        HTTPException: 404 if the issue does not exist.
    """
    _require_issue(issue_id, issue_service)
    attachments = service.list_for_issue(issue_id)
    return [AttachmentRead.model_validate(a) for a in attachments]


@router.post(
    "/", response_model=AttachmentRead, status_code=status.HTTP_201_CREATED
)
async def upload_attachment(
    issue_id: int,
    file: UploadFile,
    caption: str = "",
    service: AttachmentService = Depends(get_attachment_service),
    issue_service: IssueService = Depends(get_issue_service),
) -> AttachmentRead:
    """Upload a file and attach it to an issue.

    Args:
        issue_id: The parent issue's primary key.
        file: The file to upload.
        caption: Optional description of the attachment.
        service: Injected AttachmentService.
        issue_service: Injected IssueService for parent existence check.

    Returns:
        The created AttachmentRead schema.

    Raises:
        HTTPException: 400 if the file data cannot be read or validation fails.
        HTTPException: 404 if the issue does not exist.
    """
    _require_issue(issue_id, issue_service)
    filename = file.filename or "upload"
    try:
        data = await file.read()
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Could not read file: {exc}")

    try:
        attachment = service.save_attachment(
            issue_id=issue_id,
            filename=filename,
            data=data,
            caption=caption,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    return AttachmentRead.model_validate(attachment)


@router.delete("/{attachment_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_attachment(
    issue_id: int,
    attachment_id: int,
    service: AttachmentService = Depends(get_attachment_service),
    issue_service: IssueService = Depends(get_issue_service),
) -> None:
    """Delete an attachment record and its stored file.

    Args:
        issue_id: The parent issue's primary key.
        attachment_id: The attachment's primary key.
        service: Injected AttachmentService.
        issue_service: Injected IssueService for parent existence check.

    Raises:
        HTTPException: 404 if the issue or attachment is not found.
    """
    _require_issue(issue_id, issue_service)
    if not service.delete_attachment(attachment_id):
        raise HTTPException(
            status_code=404,
            detail=f"Attachment {attachment_id} not found.",
        )
