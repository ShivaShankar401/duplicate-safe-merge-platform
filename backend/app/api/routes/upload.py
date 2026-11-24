"""CSV upload and ingestion endpoints."""
import os
from fastapi import APIRouter, Depends, UploadFile, File, HTTPException
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session

from ...core.database import get_db
from ...core.config import get_settings
from ...services.ingestion import ingest_csv
from ...schemas.schemas import UploadSessionResponse

router = APIRouter()
settings = get_settings()


@router.post("/upload", response_model=UploadSessionResponse, tags=["Ingestion"])
async def upload_csv(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
):
    """Upload a CSV file and ingest records into the database."""
    if not file.filename.endswith(".csv"):
        raise HTTPException(status_code=400, detail="Only .csv files are accepted.")

    contents = await file.read()
    size_mb = len(contents) / (1024 * 1024)
    if size_mb > settings.MAX_UPLOAD_SIZE_MB:
        raise HTTPException(
            status_code=413,
            detail=f"File exceeds {settings.MAX_UPLOAD_SIZE_MB} MB limit.",
        )

    session, errors = ingest_csv(db, contents, file.filename)

    response = UploadSessionResponse(
        id=session.id,
        filename=session.filename,
        total_rows=session.total_rows or 0,
        ingested_rows=session.ingested_rows or 0,
        skipped_rows=session.skipped_rows or 0,
        status=session.status,
        created_at=session.created_at,
    )

    if errors:
        return JSONResponse(
            status_code=207,
            content={**response.model_dump(mode="json"), "errors": errors[:20]},
        )

    return response


@router.get("/uploads", tags=["Ingestion"])
def list_uploads(db: Session = Depends(get_db)):
    """List all upload sessions."""
    from ...models.upload import UploadSession
    sessions = db.query(UploadSession).order_by(UploadSession.id.desc()).all()
    return [
        {
            "id": s.id,
            "filename": s.filename,
            "total_rows": s.total_rows,
            "ingested_rows": s.ingested_rows,
            "status": s.status,
            "created_at": str(s.created_at),
        }
        for s in sessions
    ]
