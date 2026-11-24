"""Duplicate detection, diagnosis, and repair endpoints."""
import json
from typing import List
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ...core.database import get_db
from ...models.duplicate_group import DuplicateGroup
from ...models.record import Record
from ...services.detection import detect_and_diagnose
from ...services.repair import get_repair_preview, confirm_repair
from ...schemas.schemas import RepairConfirmRequest

router = APIRouter()


@router.post("/duplicates/detect", tags=["Duplicates"])
def run_detection(db: Session = Depends(get_db)):
    """Scan all records and build/update duplicate groups."""
    result = detect_and_diagnose(db)
    return {"message": "Detection complete", **result}


@router.get("/duplicates", tags=["Duplicates"])
def list_duplicate_groups(
    db: Session = Depends(get_db),
    repair_status: str = None,
):
    """List all duplicate groups, optionally filtered by repair status."""
    q = db.query(DuplicateGroup)
    if repair_status:
        q = q.filter(DuplicateGroup.repair_status == repair_status)
    groups = q.order_by(DuplicateGroup.id).all()

    return [
        {
            "id": g.id,
            "order_id": g.order_id,
            "record_count": g.record_count,
            "survivor_record_id": g.survivor_record_id,
            "classification": g.classification,
            "confidence_score": g.confidence_score,
            "evidence": json.loads(g.evidence) if g.evidence else {},
            "recommendation": g.recommendation,
            "repair_status": g.repair_status,
            "created_at": str(g.created_at),
        }
        for g in groups
    ]


@router.get("/duplicates/{group_id}/preview", tags=["Duplicates"])
def preview_repair(group_id: int, db: Session = Depends(get_db)):
    """Preview the repair for a specific duplicate group."""
    result = get_repair_preview(db, group_id)
    if "error" in result:
        raise HTTPException(status_code=404, detail=result["error"])

    survivor = result["survivor"]
    duplicates = result["duplicates"]

    def rec_to_dict(r):
        return {
            "id": r.id,
            "order_id": r.order_id,
            "customer_name": r.customer_name,
            "product_name": r.product_name,
            "quantity": r.quantity,
            "unit_price": r.unit_price,
            "total_amount": r.total_amount,
            "order_date": r.order_date,
            "record_status": r.record_status,
            "is_survivor": r.is_survivor,
            "checksum": r.checksum,
        }

    return {
        "group_id": result["group_id"],
        "order_id": result["order_id"],
        "survivor": rec_to_dict(survivor),
        "duplicates": [rec_to_dict(d) for d in duplicates],
        "action": result["action"],
        "classification": result["classification"],
    }


@router.post("/duplicates/repair", tags=["Duplicates"])
def repair_duplicates(payload: RepairConfirmRequest, db: Session = Depends(get_db)):
    """Confirm and execute repair for a list of duplicate group IDs."""
    result = confirm_repair(db, payload.group_ids)
    return {"message": "Repair complete", **result}


@router.post("/duplicates/repair/all", tags=["Duplicates"])
def repair_all(db: Session = Depends(get_db)):
    """Repair ALL pending duplicate groups in one shot."""
    pending_ids = [
        g.id for g in db.query(DuplicateGroup)
        .filter(DuplicateGroup.repair_status.in_(["pending", "previewed"]))
        .all()
    ]
    if not pending_ids:
        return {"message": "No pending groups to repair", "repaired_groups": 0}
    result = confirm_repair(db, pending_ids)
    return {"message": "Bulk repair complete", **result}
