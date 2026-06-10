"""FastAPI router for issue export operations — EAV schema."""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse

from issue_workbench.api.dependencies import get_col_repo, get_export_service, get_issue_repo
from issue_workbench.domain.schemas import IssueListParams
from issue_workbench.infrastructure.repositories import (
    SQLAlchemyColumnRepository,
    SQLAlchemyIssueRepository,
)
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
    search: str | None = None,
    filter_col: str | None = None,
    filter_val: str | None = None,
    issue_repo: SQLAlchemyIssueRepository = Depends(get_issue_repo),
    col_repo: SQLAlchemyColumnRepository = Depends(get_col_repo),
    export_service: ExportService = Depends(get_export_service),
) -> StreamingResponse:
    params = IssueListParams(
        search=search,
        filter_col=filter_col,
        filter_val=filter_val,
        page=1,
        page_size=500,
    )
    issues, total = issue_repo.list_filtered(params)
    if total > 500:
        all_issues = list(issues)
        for page in range(2, (total // 500) + 2):
            more, _ = issue_repo.list_filtered(
                IssueListParams(search=search, filter_col=filter_col,
                                filter_val=filter_val, page=page, page_size=500)
            )
            all_issues.extend(more)
        issues = all_issues

    columns = col_repo.list_ordered()

    try:
        file_bytes, media_type = export_service.export(issues, columns, format)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    filename = _FILENAMES.get(format.lower(), f"issues_export.{format}")
    return StreamingResponse(
        iter([file_bytes]),
        media_type=media_type,
        headers={"Content-Disposition": f"attachment; filename={filename}"},
    )
