"""FastAPI router for Issue CRUD and lifecycle operations."""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Response, status

from issue_workbench.api.dependencies import get_issue_service
from issue_workbench.domain.enums import IssueStatus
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
    TransitionRequest,
)
from issue_workbench.services.issue_service import IssueService

router = APIRouter(prefix="/api/issues", tags=["issues"])


def _require_issue(id: int, service: IssueService) -> None:
    """Raise 404 if the issue does not exist."""
    if service.get_issue(id) is None:
        raise HTTPException(status_code=404, detail=f"Issue {id} not found.")


@router.get("/", response_model=IssueListResponse)
def list_issues(
    status: IssueStatus | None = None,
    category: str | None = None,
    priority: str | None = None,
    issue_type: str | None = None,
    search: str | None = None,
    sort_by: str = "updated_at",
    sort_dir: str = "desc",
    page: int = 1,
    page_size: int = 50,
    service: IssueService = Depends(get_issue_service),
) -> IssueListResponse:
    """List issues with optional filtering, sorting, and pagination.

    Args:
        status: Filter by issue status.
        category: Filter by category.
        priority: Filter by priority.
        issue_type: Filter by issue type.
        search: Free-text search across title and description.
        sort_by: Column to sort by.
        sort_dir: Sort direction ('asc' or 'desc').
        page: Page number (1-based).
        page_size: Number of results per page.
        service: Injected IssueService.

    Returns:
        IssueListResponse with items, total, page, and page_size.
    """
    from issue_workbench.domain.enums import IssueType, Priority

    params = IssueListParams(
        status=status,
        category=category,
        priority=Priority(priority) if priority else None,
        issue_type=IssueType(issue_type) if issue_type else None,
        search=search,
        sort_by=sort_by,
        sort_dir=sort_dir,
        page=page,
        page_size=page_size,
    )
    items, total = service.list_issues(params)
    return IssueListResponse(
        items=[IssueRead.model_validate(i) for i in items],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.delete("/", status_code=status.HTTP_204_NO_CONTENT)
def clear_all_issues(
    response: Response,
    service: IssueService = Depends(get_issue_service),
) -> None:
    """Delete every issue and all its child records.

    Args:
        response: FastAPI response object (used to set HX-Redirect header).
        service: Injected IssueService.
    """
    service.clear_all_issues()
    response.headers["HX-Redirect"] = "/"


@router.post("/", response_model=IssueRead, status_code=status.HTTP_201_CREATED)
def create_issue(
    data: IssueCreate,
    service: IssueService = Depends(get_issue_service),
) -> IssueRead:
    """Create a new issue.

    Args:
        data: Issue creation data.
        service: Injected IssueService.

    Returns:
        The created Issue.
    """
    issue = service.create_issue(data)
    return IssueRead.model_validate(issue)


@router.get("/{id}", response_model=IssueRead)
def get_issue(
    id: int,
    service: IssueService = Depends(get_issue_service),
) -> IssueRead:
    """Retrieve a single issue by ID.

    Args:
        id: Issue primary key.
        service: Injected IssueService.

    Returns:
        The Issue if found.

    Raises:
        HTTPException: 404 if not found.
    """
    issue = service.get_issue(id)
    if issue is None:
        raise HTTPException(status_code=404, detail=f"Issue {id} not found.")
    return IssueRead.model_validate(issue)


@router.put("/{id}", response_model=IssueRead)
def update_issue(
    id: int,
    data: IssueUpdate,
    service: IssueService = Depends(get_issue_service),
) -> IssueRead:
    """Update fields of an existing issue.

    Args:
        id: Issue primary key.
        data: Partial update data.
        service: Injected IssueService.

    Returns:
        The updated Issue.

    Raises:
        HTTPException: 404 if not found.
    """
    issue = service.update_issue(id, data)
    if issue is None:
        raise HTTPException(status_code=404, detail=f"Issue {id} not found.")
    return IssueRead.model_validate(issue)


@router.delete("/{id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_issue(
    id: int,
    service: IssueService = Depends(get_issue_service),
) -> None:
    """Delete an issue and all its child records.

    Args:
        id: Issue primary key.
        service: Injected IssueService.

    Raises:
        HTTPException: 404 if not found.
    """
    if not service.delete_issue(id):
        raise HTTPException(status_code=404, detail=f"Issue {id} not found.")


@router.post("/{id}/transition", response_model=IssueRead)
def transition_issue(
    id: int,
    body: TransitionRequest,
    service: IssueService = Depends(get_issue_service),
) -> IssueRead:
    """Transition an issue to a new lifecycle status.

    Args:
        id: Issue primary key.
        body: Typed transition request with 'status' field.
        service: Injected IssueService.

    Returns:
        The updated Issue.

    Raises:
        HTTPException: 400 if the transition is invalid, 404 if not found.
    """
    try:
        issue = service.transition_issue(id, body.status)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    if issue is None:
        raise HTTPException(status_code=404, detail=f"Issue {id} not found.")
    return IssueRead.model_validate(issue)


# ---------------------------------------------------------------------------
# Links
# ---------------------------------------------------------------------------


@router.post("/{id}/links", response_model=LinkRead, status_code=status.HTTP_201_CREATED)
def add_link(
    id: int,
    data: LinkCreate,
    service: IssueService = Depends(get_issue_service),
) -> LinkRead:
    """Attach a new link to an issue.

    Args:
        id: Issue primary key.
        data: Link creation data.
        service: Injected IssueService.

    Returns:
        The created Link.

    Raises:
        HTTPException: 404 if the issue does not exist.
    """
    _require_issue(id, service)
    link = service.add_link(id, data)
    return LinkRead.model_validate(link)


@router.delete(
    "/{id}/links/{link_id}", status_code=status.HTTP_204_NO_CONTENT
)
def remove_link(
    id: int,
    link_id: int,
    service: IssueService = Depends(get_issue_service),
) -> None:
    """Remove a link from an issue.

    Args:
        id: Issue primary key (used for routing, not re-validated here).
        link_id: Link primary key.
        service: Injected IssueService.

    Raises:
        HTTPException: 404 if the link is not found.
    """
    if not service.remove_link(link_id):
        raise HTTPException(status_code=404, detail=f"Link {link_id} not found.")


# ---------------------------------------------------------------------------
# Decisions
# ---------------------------------------------------------------------------


@router.post(
    "/{id}/decisions", response_model=DecisionRead, status_code=status.HTTP_201_CREATED
)
def add_decision(
    id: int,
    data: DecisionCreate,
    service: IssueService = Depends(get_issue_service),
) -> DecisionRead:
    """Record a decision for an issue.

    Args:
        id: Issue primary key.
        data: Decision creation data.
        service: Injected IssueService.

    Returns:
        The created Decision.

    Raises:
        HTTPException: 404 if the issue does not exist.
    """
    _require_issue(id, service)
    decision = service.add_decision(id, data)
    return DecisionRead.model_validate(decision)


@router.delete(
    "/{id}/decisions/{decision_id}", status_code=status.HTTP_204_NO_CONTENT
)
def remove_decision(
    id: int,
    decision_id: int,
    service: IssueService = Depends(get_issue_service),
) -> None:
    """Remove a decision from an issue.

    Args:
        id: Issue primary key.
        decision_id: Decision primary key.
        service: Injected IssueService.

    Raises:
        HTTPException: 404 if not found.
    """
    if not service.remove_decision(decision_id):
        raise HTTPException(
            status_code=404, detail=f"Decision {decision_id} not found."
        )


# ---------------------------------------------------------------------------
# Action items
# ---------------------------------------------------------------------------


@router.post(
    "/{id}/actions",
    response_model=ActionItemRead,
    status_code=status.HTTP_201_CREATED,
)
def add_action_item(
    id: int,
    data: ActionItemCreate,
    service: IssueService = Depends(get_issue_service),
) -> ActionItemRead:
    """Add a next-action item to an issue.

    Args:
        id: Issue primary key.
        data: ActionItem creation data.
        service: Injected IssueService.

    Returns:
        The created ActionItem.

    Raises:
        HTTPException: 404 if the issue does not exist.
    """
    _require_issue(id, service)
    item = service.add_action_item(id, data)
    return ActionItemRead.model_validate(item)


@router.put(
    "/{id}/actions/{action_id}", response_model=ActionItemRead
)
def update_action_item(
    id: int,
    action_id: int,
    data: ActionItemUpdate,
    service: IssueService = Depends(get_issue_service),
) -> ActionItemRead:
    """Update a next-action item.

    Args:
        id: Issue primary key.
        action_id: ActionItem primary key.
        data: Partial update data.
        service: Injected IssueService.

    Returns:
        The updated ActionItem.

    Raises:
        HTTPException: 404 if not found.
    """
    item = service.update_action_item(action_id, data)
    if item is None:
        raise HTTPException(
            status_code=404, detail=f"ActionItem {action_id} not found."
        )
    return ActionItemRead.model_validate(item)


@router.delete(
    "/{id}/actions/{action_id}", status_code=status.HTTP_204_NO_CONTENT
)
def remove_action_item(
    id: int,
    action_id: int,
    service: IssueService = Depends(get_issue_service),
) -> None:
    """Remove an action item from an issue.

    Args:
        id: Issue primary key.
        action_id: ActionItem primary key.
        service: Injected IssueService.

    Raises:
        HTTPException: 404 if not found.
    """
    if not service.remove_action_item(action_id):
        raise HTTPException(
            status_code=404, detail=f"ActionItem {action_id} not found."
        )
