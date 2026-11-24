"""Reports and CSV export endpoints."""
import io
import csv
import json
from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
from sqlalchemy import func

from ...core.database import get_db
from ...models.record import Record, RecordStatus
from ...models.duplicate_group import DuplicateGroup
from ...models.lineage import DataLineage

router = APIRouter()


@router.get("/reports/summary", tags=["Reports"])
def get_summary_report(db: Session = Depends(get_db)):
    """Full summary statistics for reports page."""
    total = db.query(func.count(Record.id)).scalar() or 0
    active = db.query(func.count(Record.id)).filter(Record.record_status == RecordStatus.ACTIVE).scalar() or 0
    duplicate = db.query(func.count(Record.id)).filter(Record.record_status == RecordStatus.DUPLICATE).scalar() or 0
    repaired = db.query(func.count(Record.id)).filter(Record.record_status == RecordStatus.REPAIRED).scalar() or 0
    archived = db.query(func.count(Record.id)).filter(Record.record_status == "archived").scalar() or 0

    # Classification breakdown
    class_counts = (
        db.query(DuplicateGroup.classification, func.count(DuplicateGroup.id))
        .group_by(DuplicateGroup.classification)
        .all()
    )

    # Region breakdown
    region_counts = (
        db.query(Record.region, func.count(Record.id))
        .filter(Record.record_status == RecordStatus.ACTIVE)
        .group_by(Record.region)
        .all()
    )

    # Category breakdown
    category_counts = (
        db.query(Record.category, func.count(Record.id))
        .filter(Record.record_status == RecordStatus.ACTIVE)
        .group_by(Record.category)
        .all()
    )

    return {
        "record_counts": {
            "total": total,
            "active": active,
            "duplicate": duplicate,
            "repaired": repaired,
            "archived": archived,
        },
        "classification_breakdown": [
            {"classification": c, "count": n} for c, n in class_counts
        ],
        "region_breakdown": [
            {"region": r or "Unknown", "count": n} for r, n in region_counts
        ],
        "category_breakdown": [
            {"category": c or "Unknown", "count": n} for c, n in category_counts
        ],
    }


@router.get("/reports/lineage", tags=["Reports"])
def get_lineage(
    db: Session = Depends(get_db),
    order_id: str = None,
    limit: int = 100,
):
    """Data lineage events, optionally filtered by order_id."""
    q = db.query(DataLineage)
    if order_id:
        q = q.filter(DataLineage.order_id == order_id)
    events = q.order_by(DataLineage.id.desc()).limit(limit).all()

    return [
        {
            "id": e.id,
            "operation": e.operation,
            "entity_type": e.entity_type,
            "entity_id": e.entity_id,
            "order_id": e.order_id,
            "before_state": json.loads(e.before_state) if e.before_state else None,
            "after_state": json.loads(e.after_state) if e.after_state else None,
            "metadata": json.loads(e.extra_metadata) if e.extra_metadata else None,
            "created_at": str(e.created_at),
        }
        for e in events
    ]


@router.get("/reports/export/records", tags=["Reports"])
def export_records_csv(db: Session = Depends(get_db), status: str = None):
    """Stream a CSV export of records."""
    q = db.query(Record)
    if status:
        q = q.filter(Record.record_status == status)
    records = q.all()

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow([
        "id", "order_id", "customer_name", "customer_email", "product_name",
        "category", "quantity", "unit_price", "total_amount", "discount",
        "payment_method", "order_date", "ship_date", "region", "salesperson",
        "status", "record_status", "is_survivor", "source_file", "ingested_at",
    ])
    for r in records:
        writer.writerow([
            r.id, r.order_id, r.customer_name, r.customer_email, r.product_name,
            r.category, r.quantity, r.unit_price, r.total_amount, r.discount,
            r.payment_method, r.order_date, r.ship_date, r.region, r.salesperson,
            r.status, r.record_status, r.is_survivor, r.source_file, r.ingested_at,
        ])
    output.seek(0)

    return StreamingResponse(
        io.BytesIO(output.getvalue().encode()),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=records_export.csv"},
    )
