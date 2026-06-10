"""FastAPI router for issue export operations."""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse

from issue_workbench.api.dependencies import get_export_service, get_issue_repo
from issue_workbench.domain.enums import IssueStatus
from issue_workbench.infrastructure.repositories import SQLAlchemyIssueRepository
from issue_workbench.services.export_service import ExportService

router = APIRouter(prefix="/api/exports", tags=["exports"])

_FILENAMES: dict[str, str] = {
    "csv": "issues_export.csv",
    "xlsx": "issues_export.xlsx",
    "markdown": "issues_export.md",
}


@router.get("/")
def export_issues(
    format: str = "csv",
    status: IssueStatus | None = None,
    category: str | None = None,
    issue_repo: SQLAlchemyIssueRepository = Depends(get_issue_repo),
    export_service: ExportService = Depends(get_export_service),
) -> StreamingResponse:
    """Export issues as a downloadable file.

    Applies optional status and category filters, then streams the result
    as an attachment in the requested format.

    Args:
        format: Export format — 'csv', 'xlsx', or 'markdown'.
        status: Optional filter by IssueStatus.
        category: Optional filter by category string.
        issue_repo: Injected issue repository.
        export_service: Injected ExportService.

    Returns:
        StreamingResponse with the export file as an attachment.

    Raises:
        HTTPException: 400 if the format is unsupported.
    """
    from issue_workbench.domain.schemas import IssueListParams

    # Use max allowed page_size; for very large datasets repeat-page or
    # extend the limit in future. 500 is the schema maximum.
    params = IssueListParams(
        status=status,
        category=category,
        page=1,
        page_size=500,
    )
    issues, total = issue_repo.list_filtered(params)
    # If there are more than 500 issues, fetch subsequent pages
    if total > 500:
        all_issues = list(issues)
        for page in range(2, (total // 500) + 2):
            more_params = IssueListParams(
                status=status,
                category=category,
                page=page,
                page_size=500,
            )
            more, _ = issue_repo.list_filtered(more_params)
            all_issues.extend(more)
        issues = all_issues

    try:
        file_bytes, media_type = export_service.export(issues, format)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    filename = _FILENAMES.get(format.lower(), f"issues_export.{format}")
    return StreamingResponse(
        iter([file_bytes]),
        media_type=media_type,
        headers={"Content-Disposition": f"attachment; filename={filename}"},
    )
