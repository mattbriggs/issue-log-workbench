"""FastAPI application factory."""
from __future__ import annotations

import logging
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Optional

from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from sqlalchemy import text as sql_text
from sqlalchemy.orm import Session

from issue_workbench.api.dependencies import get_db_session
from issue_workbench.api.routes import attachments, dashboard, exports, imports, issues
from issue_workbench.config import settings
from issue_workbench.infrastructure.database import init_db

logger = logging.getLogger(__name__)

# Resolve template and static directories relative to this file
_HERE = Path(__file__).parent
_TEMPLATES_DIR = _HERE / "web" / "templates"
_STATIC_DIR = _HERE / "web" / "static"

templates = Jinja2Templates(directory=str(_TEMPLATES_DIR))


@asynccontextmanager
async def _lifespan(app: FastAPI):
    """Manage application lifespan with startup diagnostics."""
    logger.info("=== Issue Log Workbench startup ===")
    logger.info("Data dir: %s", settings.data_dir)
    logger.info("DB path: %s", settings.db_path)
    logger.info("Attachments dir: %s", settings.attachments_dir)
    logger.info("Debug mode: %s", settings.debug)
    logger.info("Log format: %s", settings.log_format)
    init_db()
    logger.info("Database initialised. Application ready.")
    yield
    logger.info("Application shutdown.")


def create_app() -> FastAPI:
    """Create and configure the FastAPI application.

    Mounts all API routers, serves static files, and registers web page
    routes that return Jinja2 TemplateResponse objects. Initialises the
    database on startup via the lifespan context manager.

    Returns:
        Configured FastAPI instance with all routers and middleware.
    """
    app = FastAPI(
        title=settings.app_name,
        version="0.1.0",
        description="Local-first issue workflow workbench backed by SQLite.",
        lifespan=_lifespan,
    )

    # ------------------------------------------------------------------
    # Global exception handlers — standardised error payload shape
    # ------------------------------------------------------------------

    @app.exception_handler(HTTPException)
    async def _http_error_handler(request: Request, exc: HTTPException) -> JSONResponse:
        return JSONResponse(
            status_code=exc.status_code,
            content={"error": {"code": str(exc.status_code), "message": exc.detail, "details": None}},
        )

    @app.exception_handler(RequestValidationError)
    async def _validation_error_handler(request: Request, exc: RequestValidationError) -> JSONResponse:
        return JSONResponse(
            status_code=422,
            content={"error": {"code": "validation_error", "message": "Request validation failed", "details": exc.errors()}},
        )

    # ------------------------------------------------------------------
    # API routers
    # ------------------------------------------------------------------
    app.include_router(issues.router)
    app.include_router(imports.router)
    app.include_router(dashboard.router)
    app.include_router(exports.router)
    app.include_router(attachments.router)

    # ------------------------------------------------------------------
    # Static files
    # ------------------------------------------------------------------
    app.mount("/static", StaticFiles(directory=str(_STATIC_DIR)), name="static")

    # ------------------------------------------------------------------
    # Health endpoint
    # ------------------------------------------------------------------

    @app.get("/health", tags=["ops"])
    async def health(db: Session = Depends(get_db_session)) -> dict:
        """Return application and database health status.

        Args:
            db: Injected database session.

        Returns:
            Dict with 'status', 'db', and 'version' keys.
        """
        try:
            db.execute(sql_text("SELECT 1"))
            db_status = "ok"
        except Exception as exc:
            logger.error("Health check DB failure: %s", exc)
            db_status = "error"
        overall = "ok" if db_status == "ok" else "degraded"
        return {"status": overall, "db": db_status, "version": "0.1.0"}

    # ------------------------------------------------------------------
    # Web page routes — use Depends(get_db_session) so tests can override
    # ------------------------------------------------------------------

    @app.get("/", response_class=HTMLResponse)
    async def list_page(
        request: Request,
        status: str = "",
        category: str = "",
        priority: str = "",
        issue_type: str = "",
        search: str = "",
        sort_by: str = "updated_at",
        sort_dir: str = "desc",
        page: int = 1,
        page_size: int = 50,
        db: Session = Depends(get_db_session),
    ) -> HTMLResponse:
        """Render the issue list page.

        Args:
            request: The incoming HTTP request.
            status: Optional status filter.
            category: Optional category filter.
            priority: Optional priority filter.
            issue_type: Optional type filter.
            search: Optional text search.
            sort_by: Column to sort by.
            sort_dir: Sort direction.
            page: Page number.
            page_size: Items per page.
            db: Injected database session.

        Returns:
            Rendered list.html template.
        """
        from issue_workbench.domain.enums import IssueStatus, IssueType, Priority
        from issue_workbench.domain.schemas import IssueListParams
        from issue_workbench.infrastructure.repositories import SQLAlchemyIssueRepository

        repo = SQLAlchemyIssueRepository(db)
        params = IssueListParams(
            status=IssueStatus(status) if status else None,
            category=category if category else None,
            priority=Priority(priority) if priority else None,
            issue_type=IssueType(issue_type) if issue_type else None,
            search=search if search else None,
            sort_by=sort_by,
            sort_dir=sort_dir,
            page=page,
            page_size=page_size,
        )
        issues_list, total = repo.list_filtered(params)

        return templates.TemplateResponse(
            request,
            "list.html",
            {
                "issues": issues_list,
                "total": total,
                "page": page,
                "page_size": page_size,
                "sort_by": sort_by,
                "sort_dir": sort_dir,
                "filters": {
                    "status": status,
                    "category": category,
                    "priority": priority,
                    "issue_type": issue_type,
                    "search": search,
                },
                "messages": [],
            },
        )

    @app.get("/issues/new", response_class=HTMLResponse)
    async def new_issue_page(request: Request) -> HTMLResponse:
        """Render the new-issue creation page.

        Args:
            request: The incoming HTTP request.

        Returns:
            Rendered detail.html template pre-filled with empty defaults.
        """
        from datetime import datetime, timezone

        from issue_workbench.domain.enums import IssueStatus, IssueType, Priority
        from issue_workbench.domain.models import Issue

        empty = Issue(
            id=0,
            title="",
            status=IssueStatus.IMPORTED.value,
            priority=Priority.UNKNOWN.value,
            issue_type=IssueType.OTHER.value,
            created_at=datetime.now(timezone.utc),
            updated_at=datetime.now(timezone.utc),
        )
        empty.links = []
        empty.attachments = []
        empty.decisions = []
        empty.action_items = []

        return templates.TemplateResponse(
            request,
            "detail.html",
            {
                "issue": empty,
                "statuses": list(IssueStatus),
                "priorities": list(Priority),
                "issue_types": list(IssueType),
                "transitions": [],
                "messages": [],
            },
        )

    @app.get("/issues/{id}", response_class=HTMLResponse)
    async def detail_page(
        request: Request,
        id: int,
        db: Session = Depends(get_db_session),
    ) -> HTMLResponse:
        """Render the issue detail / edit page.

        Args:
            request: The incoming HTTP request.
            id: The Issue's primary key.
            db: Injected database session.

        Returns:
            Rendered detail.html template with the issue data.

        Raises:
            HTTPException: 404 if the issue does not exist.
        """
        from issue_workbench.domain.enums import IssueStatus, IssueType, Priority
        from issue_workbench.infrastructure.repositories import SQLAlchemyIssueRepository
        from issue_workbench.services.issue_service import VALID_TRANSITIONS

        repo = SQLAlchemyIssueRepository(db)
        issue = repo.get_by_id(id)

        if issue is None:
            raise HTTPException(status_code=404, detail=f"Issue {id} not found.")

        current_status = IssueStatus(issue.status)
        allowed = VALID_TRANSITIONS.get(current_status, set())
        transition_labels = {
            IssueStatus.TRIAGED: "Triage",
            IssueStatus.IN_REVIEW: "Start Review",
            IssueStatus.BLOCKED: "Mark Blocked",
            IssueStatus.RESOLVED: "Resolve",
            IssueStatus.CLOSED: "Close",
            IssueStatus.REOPENED: "Reopen",
        }
        transitions = [
            (s.value, transition_labels.get(s, s.value.replace("_", " ").title()))
            for s in allowed
        ]

        return templates.TemplateResponse(
            request,
            "detail.html",
            {
                "issue": issue,
                "statuses": list(IssueStatus),
                "priorities": list(Priority),
                "issue_types": list(IssueType),
                "transitions": transitions,
                "messages": [],
            },
        )

    @app.get("/dashboard", response_class=HTMLResponse)
    async def dashboard_page(
        request: Request,
        db: Session = Depends(get_db_session),
    ) -> HTMLResponse:
        """Render the dashboard statistics page.

        Args:
            request: The incoming HTTP request.
            db: Injected database session.

        Returns:
            Rendered dashboard.html template with summary data.
        """
        from issue_workbench.domain.enums import IssueStatus
        from issue_workbench.infrastructure.repositories import SQLAlchemyIssueRepository
        from issue_workbench.services.dashboard_service import DashboardService

        repo = SQLAlchemyIssueRepository(db)
        svc = DashboardService(issue_repo=repo)
        summary = svc.get_summary()

        closed_count = summary.by_status.get(IssueStatus.CLOSED.value, 0)
        open_count = summary.total - closed_count

        return templates.TemplateResponse(
            request,
            "dashboard.html",
            {
                "summary": summary,
                "open_count": open_count,
                "messages": [],
            },
        )

    @app.get("/import", response_class=HTMLResponse)
    async def import_page(request: Request) -> HTMLResponse:
        """Render the import page.

        Args:
            request: The incoming HTTP request.

        Returns:
            Rendered import.html template.
        """
        return templates.TemplateResponse(
            request, "import.html", {"messages": []}
        )

    return app


app = create_app()
