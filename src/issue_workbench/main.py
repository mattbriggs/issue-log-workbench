"""FastAPI application factory."""
from __future__ import annotations

import logging
from contextlib import asynccontextmanager
from pathlib import Path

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

_HERE = Path(__file__).parent
_TEMPLATES_DIR = _HERE / "web" / "templates"
_STATIC_DIR = _HERE / "web" / "static"

templates = Jinja2Templates(directory=str(_TEMPLATES_DIR))


@asynccontextmanager
async def _lifespan(app: FastAPI):
    logger.info("=== Issue Log Workbench startup ===")
    logger.info("Data dir: %s", settings.data_dir)
    logger.info("DB path: %s", settings.db_path)
    init_db()
    logger.info("Database initialised. Application ready.")
    yield
    logger.info("Application shutdown.")


def create_app() -> FastAPI:
    app = FastAPI(
        title=settings.app_name,
        version="0.2.0",
        description="Local-first issue workbench — schema-on-write EAV model.",
        lifespan=_lifespan,
    )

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

    app.include_router(issues.router)
    app.include_router(imports.router)
    app.include_router(dashboard.router)
    app.include_router(exports.router)
    app.include_router(attachments.router)

    app.mount("/static", StaticFiles(directory=str(_STATIC_DIR)), name="static")

    @app.get("/health", tags=["ops"])
    async def health(db: Session = Depends(get_db_session)) -> dict:
        try:
            db.execute(sql_text("SELECT 1"))
            db_status = "ok"
        except Exception as exc:
            logger.error("Health check DB failure: %s", exc)
            db_status = "error"
        return {"status": "ok" if db_status == "ok" else "degraded", "db": db_status, "version": "0.2.0"}

    # ------------------------------------------------------------------
    # Web page routes
    # ------------------------------------------------------------------

    def _get_columns(db: Session):
        from issue_workbench.infrastructure.repositories import SQLAlchemyColumnRepository
        return SQLAlchemyColumnRepository(db).list_ordered()

    @app.get("/", response_class=HTMLResponse)
    async def list_page(
        request: Request,
        search: str = "",
        filter_col: str = "",
        filter_val: str = "",
        sort_by: str = "updated_at",
        sort_dir: str = "desc",
        page: int = 1,
        page_size: int = 50,
        db: Session = Depends(get_db_session),
    ) -> HTMLResponse:
        from issue_workbench.domain.schemas import IssueListParams
        from issue_workbench.infrastructure.repositories import SQLAlchemyIssueRepository

        columns = _get_columns(db)
        repo = SQLAlchemyIssueRepository(db)
        params = IssueListParams(
            search=search or None,
            filter_col=filter_col or None,
            filter_val=filter_val or None,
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
                "columns": columns,
                "total": total,
                "page": page,
                "page_size": page_size,
                "sort_by": sort_by,
                "sort_dir": sort_dir,
                "filters": {
                    "search": search,
                    "filter_col": filter_col,
                    "filter_val": filter_val,
                },
                "messages": [],
            },
        )

    @app.get("/issues/new", response_class=HTMLResponse)
    async def new_issue_page(
        request: Request,
        db: Session = Depends(get_db_session),
    ) -> HTMLResponse:
        from datetime import datetime, timezone
        from issue_workbench.domain.models import Issue

        columns = _get_columns(db)
        empty = Issue(
            id=0,
            created_at=datetime.now(timezone.utc),
            updated_at=datetime.now(timezone.utc),
        )
        empty.issue_values = []
        empty.links = []
        empty.attachments = []
        empty.decisions = []
        empty.action_items = []

        return templates.TemplateResponse(
            request,
            "detail.html",
            {
                "issue": empty,
                "columns": columns,
                "messages": [],
            },
        )

    @app.get("/issues/{id}", response_class=HTMLResponse)
    async def detail_page(
        request: Request,
        id: int,
        db: Session = Depends(get_db_session),
    ) -> HTMLResponse:
        from issue_workbench.infrastructure.repositories import SQLAlchemyIssueRepository

        columns = _get_columns(db)
        repo = SQLAlchemyIssueRepository(db)
        issue = repo.get_by_id(id)

        if issue is None:
            raise HTTPException(status_code=404, detail=f"Issue {id} not found.")

        return templates.TemplateResponse(
            request,
            "detail.html",
            {
                "issue": issue,
                "columns": columns,
                "messages": [],
            },
        )

    @app.get("/dashboard", response_class=HTMLResponse)
    async def dashboard_page(
        request: Request,
        db: Session = Depends(get_db_session),
    ) -> HTMLResponse:
        from issue_workbench.infrastructure.repositories import (
            SQLAlchemyColumnRepository,
            SQLAlchemyIssueRepository,
        )
        from issue_workbench.services.dashboard_service import DashboardService

        col_repo = SQLAlchemyColumnRepository(db)
        issue_repo = SQLAlchemyIssueRepository(db)
        svc = DashboardService(issue_repo=issue_repo, col_repo=col_repo)
        summary = svc.get_summary()
        columns = col_repo.list_ordered()

        return templates.TemplateResponse(
            request,
            "dashboard.html",
            {
                "summary": summary,
                "column_count": len(columns),
                "recent_columns": columns[:5],
                "messages": [],
            },
        )

    @app.get("/import", response_class=HTMLResponse)
    async def import_page(request: Request) -> HTMLResponse:
        return templates.TemplateResponse(request, "import.html", {"messages": []})

    return app


app = create_app()
