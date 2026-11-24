"""Safe repair service with preview and confirmation steps."""
import json
from datetime import datetime
from typing import List, Dict, Any

from sqlalchemy.orm import Session

from ..models.record import Record, RecordStatus
from ..models.duplicate_group import DuplicateGroup
from ..models.lineage import DataLineage


def get_repair_preview(db: Session, group_id: int) -> Dict[str, Any]:
    """Return survivor + duplicates without committing any changes."""
    group = db.query(DuplicateGroup).filter(DuplicateGroup.id == group_id).first()
    if not group:
        return {"error": "Group not found"}

    records = (
        db.query(Record)
        .filter(Record.duplicate_group_id == group_id)
        .all()
    )
    survivor = next((r for r in records if r.id == group.survivor_record_id), records[0])
    duplicates = [r for r in records if r.id != survivor.id]

    # Mark group as previewed (non-destructive)
    if group.repair_status == "pending":
        group.repair_status = "previewed"
        db.commit()

    return {
        "group_id": group.id,
        "order_id": group.order_id,
        "survivor": survivor,
        "duplicates": duplicates,
        "action": "archive_duplicates",
        "classification": group.classification,
    }


def confirm_repair(db: Session, group_ids: List[int]) -> Dict[str, Any]:
    """
    Idempotent repair:
    - Marks duplicate records as ARCHIVED
    - Marks survivor as ACTIVE / is_survivor = True
    - Updates DuplicateGroup.repair_status = 'repaired'
    - Writes lineage events
    """
    repaired_groups = 0
    repaired_records = 0
    already_done = 0

    for group_id in group_ids:
        group = db.query(DuplicateGroup).filter(DuplicateGroup.id == group_id).first()
        if not group:
            continue
        if group.repair_status == "repaired":
            already_done += 1
            continue

        records = (
            db.query(Record)
            .filter(Record.duplicate_group_id == group_id)
            .all()
        )
        survivor = next(
            (r for r in records if r.id == group.survivor_record_id), None
        ) or records[0]

        for rec in records:
            before = {
                "record_status": rec.record_status,
                "is_survivor": rec.is_survivor,
            }
            if rec.id == survivor.id:
                rec.record_status = RecordStatus.REPAIRED
                rec.is_survivor = True
            else:
                rec.record_status = RecordStatus.ARCHIVED
                rec.is_survivor = False

            db.add(DataLineage(
                operation="repair",
                entity_type="record",
                entity_id=rec.id,
                order_id=group.order_id,
                before_state=json.dumps(before),
                after_state=json.dumps({
                    "record_status": rec.record_status,
                    "is_survivor": rec.is_survivor,
                }),
            ))
            repaired_records += 1

        group.repair_status = "repaired"
        group.repaired_at = datetime.utcnow()
        repaired_groups += 1

    db.commit()

    return {
        "repaired_groups": repaired_groups,
        "repaired_records": repaired_records,
        "already_repaired": already_done,
    }
