"""FastAPI router for Issue CRUD — EAV schema."""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Response, status

from issue_workbench.api.dependencies import get_issue_service
from issue_workbench.domain.schemas import (
    ActionItemCreate,
    ActionItemRead,
    ActionItemUpdate,
    DecisionCreate,
    DecisionRead,
    IssueCreate,
    IssueListParams,
    IssueListResponse,
    IssueRead,
    IssueUpdate,
    LinkCreate,
    LinkRead,
)
from issue_workbench.services.dashboard_service import _issue_to_read
from issue_workbench.services.issue_service import IssueService

router = APIRouter(prefix="/api/issues", tags=["issues"])


def _require_issue(id: int, service: IssueService) -> None:
    if service.get_issue(id) is None:
        raise HTTPException(status_code=404, detail=f"Issue {id} not found.")


@router.get("/", response_model=IssueListResponse)
def list_issues(
    search: str | None = None,
    filter_col: str | None = None,
    filter_val: str | None = None,
    sort_by: str = "updated_at",
    sort_dir: str = "desc",
    page: int = 1,
    page_size: int = 50,
    service: IssueService = Depends(get_issue_service),
) -> IssueListResponse:
    params = IssueListParams(
        search=search,
        filter_col=filter_col,
        filter_val=filter_val,
        sort_by=sort_by,
        sort_dir=sort_dir,
        page=page,
        page_size=page_size,
    )
    items, total = service.list_issues(params)
    return IssueListResponse(
        items=[_issue_to_read(i) for i in items],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.delete("/", status_code=status.HTTP_204_NO_CONTENT)
def clear_all_issues(
    response: Response,
    service: IssueService = Depends(get_issue_service),
) -> None:
    service.clear_all_issues()
    response.headers["HX-Redirect"] = "/"


@router.post("/", response_model=IssueRead, status_code=status.HTTP_201_CREATED)
def create_issue(
    data: IssueCreate,
    service: IssueService = Depends(get_issue_service),
) -> IssueRead:
    values = data.model_extra or {}
    issue = service.create_issue(
        values=values,
        source_file=data.source_file,
        source_sheet=data.source_sheet,
        source_row=data.source_row,
    )
    return _issue_to_read(issue)


@router.get("/{id}", response_model=IssueRead)
def get_issue(
    id: int,
    service: IssueService = Depends(get_issue_service),
) -> IssueRead:
    issue = service.get_issue(id)
    if issue is None:
        raise HTTPException(status_code=404, detail=f"Issue {id} not found.")
    return _issue_to_read(issue)


@router.put("/{id}", response_model=IssueRead)
def update_issue(
    id: int,
    data: IssueUpdate,
    service: IssueService = Depends(get_issue_service),
) -> IssueRead:
    values = data.model_extra or {}
    issue = service.update_issue(id, values)
    if issue is None:
        raise HTTPException(status_code=404, detail=f"Issue {id} not found.")
    return _issue_to_read(issue)


@router.delete("/{id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_issue(
    id: int,
    service: IssueService = Depends(get_issue_service),
) -> None:
    if not service.delete_issue(id):
        raise HTTPException(status_code=404, detail=f"Issue {id} not found.")


# ---------------------------------------------------------------------------
# Links
# ---------------------------------------------------------------------------


@router.post("/{id}/links", response_model=LinkRead, status_code=status.HTTP_201_CREATED)
def add_link(
    id: int,
    data: LinkCreate,
    service: IssueService = Depends(get_issue_service),
) -> LinkRead:
    _require_issue(id, service)
    link = service.add_link(id, data)
    return LinkRead.model_validate(link)


@router.delete("/{id}/links/{link_id}", status_code=status.HTTP_204_NO_CONTENT)
def remove_link(
    id: int,
    link_id: int,
    service: IssueService = Depends(get_issue_service),
) -> None:
    if not service.remove_link(link_id):
        raise HTTPException(status_code=404, detail=f"Link {link_id} not found.")


# ---------------------------------------------------------------------------
# Decisions
# ---------------------------------------------------------------------------


@router.post("/{id}/decisions", response_model=DecisionRead, status_code=status.HTTP_201_CREATED)
def add_decision(
    id: int,
    data: DecisionCreate,
    service: IssueService = Depends(get_issue_service),
) -> DecisionRead:
    _require_issue(id, service)
    decision = service.add_decision(id, data)
    return DecisionRead.model_validate(decision)


@router.delete("/{id}/decisions/{decision_id}", status_code=status.HTTP_204_NO_CONTENT)
def remove_decision(
    id: int,
    decision_id: int,
    service: IssueService = Depends(get_issue_service),
) -> None:
    if not service.remove_decision(decision_id):
        raise HTTPException(status_code=404, detail=f"Decision {decision_id} not found.")


# ---------------------------------------------------------------------------
# Action items
# ---------------------------------------------------------------------------


@router.post("/{id}/actions", response_model=ActionItemRead, status_code=status.HTTP_201_CREATED)
def add_action_item(
    id: int,
    data: ActionItemCreate,
    service: IssueService = Depends(get_issue_service),
) -> ActionItemRead:
    _require_issue(id, service)
    item = service.add_action_item(id, data)
    return ActionItemRead.model_validate(item)


@router.put("/{id}/actions/{action_id}", response_model=ActionItemRead)
def update_action_item(
    id: int,
    action_id: int,
    data: ActionItemUpdate,
    service: IssueService = Depends(get_issue_service),
) -> ActionItemRead:
    item = service.update_action_item(action_id, data)
    if item is None:
        raise HTTPException(status_code=404, detail=f"ActionItem {action_id} not found.")
    return ActionItemRead.model_validate(item)


@router.delete("/{id}/actions/{action_id}", status_code=status.HTTP_204_NO_CONTENT)
def remove_action_item(
    id: int,
    action_id: int,
    service: IssueService = Depends(get_issue_service),
) -> None:
    if not service.remove_action_item(action_id):
        raise HTTPException(status_code=404, detail=f"ActionItem {action_id} not found.")
