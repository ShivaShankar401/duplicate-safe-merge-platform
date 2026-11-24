"""Records listing and search endpoints."""
from typing import Optional
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from sqlalchemy import or_

from ...core.database import get_db
from ...models.record import Record, RecordStatus
from ...schemas.schemas import RecordResponse

router = APIRouter()


@router.get("/records", tags=["Records"])
def list_records(
    db: Session = Depends(get_db),
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=500),
    order_id: Optional[str] = None,
    status: Optional[str] = None,
    search: Optional[str] = None,
):
    """Paginated list of all records with optional filtering."""
    q = db.query(Record)

    if order_id:
        q = q.filter(Record.order_id == order_id)
    if status:
        q = q.filter(Record.record_status == status)
    if search:
        like = f"%{search}%"
        q = q.filter(
            or_(
                Record.order_id.ilike(like),
                Record.customer_name.ilike(like),
                Record.customer_email.ilike(like),
                Record.product_name.ilike(like),
            )
        )

    total = q.count()
    records = q.order_by(Record.id).offset((page - 1) * page_size).limit(page_size).all()

    return {
        "total": total,
        "page": page,
        "page_size": page_size,
        "results": [
            {
                "id": r.id,
                "order_id": r.order_id,
                "customer_name": r.customer_name,
                "customer_email": r.customer_email,
                "product_name": r.product_name,
                "category": r.category,
                "quantity": r.quantity,
                "unit_price": r.unit_price,
                "total_amount": r.total_amount,
                "payment_method": r.payment_method,
                "order_date": r.order_date,
                "region": r.region,
                "record_status": r.record_status,
                "is_survivor": r.is_survivor,
                "duplicate_group_id": r.duplicate_group_id,
                "source_file": r.source_file,
                "ingested_at": str(r.ingested_at),
            }
            for r in records
        ],
    }
