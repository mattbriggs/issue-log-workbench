"""FastAPI router for spreadsheet import operations."""
from __future__ import annotations

import json
import tempfile
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, UploadFile

from issue_workbench.api.dependencies import get_import_service
from issue_workbench.domain.schemas import ImportOptions, ImportResult
from issue_workbench.services.import_service import ImportService, XLSXParser

router = APIRouter(prefix="/api/imports", tags=["imports"])


@router.post("/sheets")
async def list_xlsx_sheets(file: UploadFile) -> dict:
    """Return the worksheet names from an uploaded XLSX file.

    Args:
        file: The uploaded XLSX file.

    Returns:
        Dict with a 'sheets' key listing worksheet names in order.

    Raises:
        HTTPException: 400 if the file is not a valid XLSX/XLS.
    """
    filename = file.filename or ""
    if not filename.lower().endswith((".xlsx", ".xls")):
        raise HTTPException(status_code=400, detail="Only XLSX/XLS files have worksheets.")

    suffix = Path(filename).suffix
    with tempfile.NamedTemporaryFile(suffix=suffix, delete=False) as tmp:
        tmp.write(await file.read())
        tmp_path = Path(tmp.name)

    try:
        sheets = XLSXParser.list_sheets(tmp_path)
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Could not read XLSX: {exc}")
    finally:
        tmp_path.unlink(missing_ok=True)

    return {"sheets": sheets}


@router.post("/", response_model=ImportResult)
async def import_file(
    file: UploadFile,
    column_map: str = "",
    sheet_name: str = "",
    service: ImportService = Depends(get_import_service),
) -> ImportResult:
    """Import issues from an uploaded CSV or XLSX file.

    Accepts a multipart file upload, saves it to a temporary path, then
    delegates to ImportService for parsing and Issue creation.

    Args:
        file: The uploaded spreadsheet file (CSV or XLSX).
        column_map: JSON-encoded dict mapping source column headers to
            canonical field names. Empty string means auto-detect.
        sheet_name: Worksheet name to import (XLSX only). Empty string
            means use the first sheet.
        service: Injected ImportService.

    Returns:
        ImportResult with created_count, skipped_count, and warnings.

    Raises:
        HTTPException: 422 if column_map JSON is malformed.
        HTTPException: 400 if the file format is unsupported.
    """
    # Parse optional column map
    col_map: dict[str, str] = {}
    if column_map.strip():
        try:
            col_map = json.loads(column_map)
        except json.JSONDecodeError as exc:
            raise HTTPException(
                status_code=422,
                detail=f"column_map is not valid JSON: {exc}",
            )

    # Write upload to a temp file (preserving the original extension)
    original_filename = file.filename or "upload"
    suffix = Path(original_filename).suffix or ".tmp"

    with tempfile.NamedTemporaryFile(suffix=suffix, delete=False) as tmp:
        content = await file.read()
        tmp.write(content)
        tmp_path = Path(tmp.name)

    try:
        options = ImportOptions(
            filename=original_filename,
            sheet_name=sheet_name if sheet_name.strip() else None,
            column_map=col_map,
        )
        result = service.import_file(tmp_path, options)
    except (ValueError, FileNotFoundError) as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    finally:
        tmp_path.unlink(missing_ok=True)

    return result
