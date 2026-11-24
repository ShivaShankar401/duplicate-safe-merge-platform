"""Dashboard statistics endpoint."""
from datetime import datetime
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy import func

from ...core.database import get_db
from ...models.record import Record, RecordStatus
from ...models.duplicate_group import DuplicateGroup
from ...models.upload import UploadSession
from ...schemas.schemas import DashboardStats

router = APIRouter()


@router.get("/dashboard/stats", response_model=DashboardStats, tags=["Dashboard"])
def get_dashboard_stats(db: Session = Depends(get_db)):
    """Aggregate statistics for the main dashboard."""
    total_records = db.query(func.count(Record.id)).scalar() or 0

    duplicate_groups = db.query(func.count(DuplicateGroup.id)).scalar() or 0

    duplicate_records = (
        db.query(func.count(Record.id))
        .filter(Record.record_status == RecordStatus.DUPLICATE)
        .scalar()
        or 0
    )

    repaired_records = (
        db.query(func.count(Record.id))
        .filter(Record.record_status == RecordStatus.REPAIRED)
        .scalar()
        or 0
    )

    active_records = (
        db.query(func.count(Record.id))
        .filter(Record.record_status == RecordStatus.ACTIVE)
        .scalar()
        or 0
    )

    pending_repair = (
        db.query(func.count(DuplicateGroup.id))
        .filter(DuplicateGroup.repair_status.in_(["pending", "previewed"]))
        .scalar()
        or 0
    )

    upload_sessions = db.query(func.count(UploadSession.id)).scalar() or 0

    return DashboardStats(
        total_records=total_records,
        duplicate_groups=duplicate_groups,
        duplicate_records=duplicate_records,
        repaired_records=repaired_records,
        active_records=active_records,
        pending_repair=pending_repair,
        upload_sessions=upload_sessions,
        last_updated=datetime.utcnow(),
    )
