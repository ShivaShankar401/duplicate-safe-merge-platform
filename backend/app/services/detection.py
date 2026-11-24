"""Duplicate detection and evidence-based diagnosis service."""
import json
from typing import List, Dict, Any
from sqlalchemy.orm import Session
from sqlalchemy import func

from ..models.record import Record, RecordStatus
from ..models.duplicate_group import DuplicateGroup
from ..models.lineage import DataLineage


def _field_diff(records: List[Record]) -> Dict[str, List[Any]]:
    """Return dict of fields that differ across the record set."""
    fields = [
        "customer_name", "customer_email", "product_name", "category",
        "quantity", "unit_price", "total_amount", "discount",
        "payment_method", "order_date", "ship_date", "region",
        "salesperson", "status",
    ]
    diff = {}
    for f in fields:
        vals = list({getattr(r, f) for r in records})
        if len(vals) > 1:
            diff[f] = [str(v) for v in vals]
    return diff


def _classify(records: List[Record], diff: Dict) -> tuple[str, float, str]:
    """Return (classification, confidence, recommendation)."""
    if len(diff) == 0:
        return "exact_duplicate", 0.99, "Safe to remove all but the earliest record."

    conflict_fields = list(diff.keys())
    high_value_conflicts = set(conflict_fields) & {
        "total_amount", "unit_price", "quantity", "status",
    }

    if high_value_conflicts:
        confidence = round(0.60 + 0.05 * len(high_value_conflicts), 2)
        return (
            "field_conflict",
            min(confidence, 0.95),
            f"Conflicts in {', '.join(high_value_conflicts)}. Human review recommended.",
        )

    dates = [r.order_date for r in records if r.order_date]
    if len(set(dates)) > 1:
        return "stale_duplicate", 0.80, "Keep the most-recent record; archive older ones."

    return "business_reorder", 0.70, "Possibly distinct re-orders. Verify with business team."


def _pick_survivor(records: List[Record]) -> Record:
    """Deterministic survivor: prefer the latest ingestion, then lowest row number."""
    sorted_recs = sorted(
        records,
        key=lambda r: (
            r.ingested_at or "",
            -(r.row_number or 0),
        ),
        reverse=True,
    )
    return sorted_recs[0]


def detect_and_diagnose(db: Session) -> Dict[str, Any]:
    """
    Scan all ACTIVE records for shared order_id values.
    Create / update DuplicateGroup rows and mark Records accordingly.
    Returns a summary dict.
    """
    # Find order_ids that appear more than once
    duplicated_ids = (
        db.query(Record.order_id)
        .filter(Record.record_status != RecordStatus.REPAIRED)
        .group_by(Record.order_id)
        .having(func.count(Record.id) > 1)
        .all()
    )
    duplicated_ids = [row[0] for row in duplicated_ids]

    groups_created = 0
    groups_updated = 0
    records_flagged = 0

    for order_id in duplicated_ids:
        records = (
            db.query(Record)
            .filter(Record.order_id == order_id,
                    Record.record_status != RecordStatus.REPAIRED)
            .order_by(Record.id)
            .all()
        )
        if len(records) < 2:
            continue

        diff = _field_diff(records)
        classification, confidence, recommendation = _classify(records, diff)
        evidence = json.dumps({"conflicting_fields": diff}, ensure_ascii=False)
        survivor = _pick_survivor(records)

        # Upsert DuplicateGroup
        group = db.query(DuplicateGroup).filter(
            DuplicateGroup.order_id == order_id
        ).first()

        if group is None:
            group = DuplicateGroup(order_id=order_id)
            db.add(group)
            groups_created += 1
        else:
            groups_updated += 1

        group.record_count = len(records)
        group.survivor_record_id = survivor.id
        group.classification = classification
        group.confidence_score = confidence
        group.evidence = evidence
        group.recommendation = recommendation
        db.flush()

        # Tag records
        for rec in records:
            rec.duplicate_group_id = group.id
            if rec.id == survivor.id:
                rec.record_status = RecordStatus.ACTIVE
                rec.is_survivor = True
            else:
                rec.record_status = RecordStatus.DUPLICATE
                rec.is_survivor = False
            records_flagged += 1

        db.add(DataLineage(
            operation="detect",
            entity_type="duplicate_group",
            entity_id=group.id,
            order_id=order_id,
            extra_metadata=json.dumps({
                "record_count": len(records),
                "classification": classification,
                "confidence": confidence,
            }),
        ))

    db.commit()

    return {
        "groups_created": groups_created,
        "groups_updated": groups_updated,
        "records_flagged": records_flagged,
        "total_duplicate_groups": groups_created + groups_updated,
    }
