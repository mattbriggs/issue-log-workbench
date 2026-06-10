"""FastAPI router for the dashboard summary endpoint."""
from __future__ import annotations

from fastapi import APIRouter, Depends

from issue_workbench.api.dependencies import get_dashboard_service
from issue_workbench.domain.schemas import DashboardSummary
from issue_workbench.services.dashboard_service import DashboardService

router = APIRouter(prefix="/api/dashboard", tags=["dashboard"])


@router.get("/", response_model=DashboardSummary)
def get_dashboard(
    service: DashboardService = Depends(get_dashboard_service),
) -> DashboardSummary:
    """Return aggregated dashboard statistics.

    Args:
        service: Injected DashboardService.

    Returns:
        DashboardSummary with counts by status, category, and type,
        plus the 10 most recently updated issues.
    """
    return service.get_summary()
