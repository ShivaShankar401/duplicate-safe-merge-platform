"""CSV ingestion service: parse, checksum, deduplicate-safe upsert."""
import hashlib
import json
import io
from datetime import datetime
from typing import Tuple

import pandas as pd
from sqlalchemy.orm import Session

from ..models.record import Record, RecordStatus
from ..models.upload import UploadSession
from ..models.lineage import DataLineage


BUSINESS_FIELDS = [
    "order_id", "customer_name", "customer_email", "product_name",
    "category", "quantity", "unit_price", "total_amount", "discount",
    "payment_method", "order_date", "ship_date", "region", "salesperson", "status",
]

COLUMN_MAP = {
    # normalise common CSV header variants
    "order id": "order_id",
    "orderid": "order_id",
    "customer": "customer_name",
    "email": "customer_email",
    "product": "product_name",
    "qty": "quantity",
    "price": "unit_price",
    "total": "total_amount",
    "disc": "discount",
    "payment": "payment_method",
    "ship date": "ship_date",
    "shipped": "ship_date",
}


def _checksum(row: dict) -> str:
    payload = json.dumps(
        {k: str(row.get(k, "")).strip().lower() for k in BUSINESS_FIELDS},
        sort_keys=True,
    )
    return hashlib.sha256(payload.encode()).hexdigest()


def _normalise_columns(df: pd.DataFrame) -> pd.DataFrame:
    df.columns = [c.strip().lower().replace(" ", "_") for c in df.columns]
    df.rename(columns=COLUMN_MAP, inplace=True)
    return df


def ingest_csv(
    db: Session,
    file_bytes: bytes,
    filename: str,
) -> Tuple[UploadSession, list]:
    """Parse CSV bytes, persist records, return (session, errors)."""

    # ── Create upload session ────────────────────────────────────────────────
    session = UploadSession(
        filename=filename,
        file_size_bytes=len(file_bytes),
        status="processing",
    )
    db.add(session)
    db.flush()  # get session.id

    errors = []
    ingested = 0
    skipped = 0

    try:
        df = pd.read_csv(io.BytesIO(file_bytes), dtype=str)
        df = _normalise_columns(df)
        df = df.where(pd.notnull(df), None)

        session.total_rows = len(df)

        if "order_id" not in df.columns:
            raise ValueError("CSV must contain an 'order_id' column.")

        for idx, row in df.iterrows():
            row_dict = row.to_dict()
            order_id = str(row_dict.get("order_id", "")).strip()
            if not order_id:
                skipped += 1
                errors.append({"row": idx + 2, "error": "Missing order_id"})
                continue

            chk = _checksum(row_dict)

            # Idempotency: skip if exact same checksum already stored
            existing = db.query(Record).filter(Record.checksum == chk).first()
            if existing:
                skipped += 1
                continue

            record = Record(
                upload_session_id=session.id,
                row_number=idx + 2,
                order_id=order_id,
                customer_name=row_dict.get("customer_name"),
                customer_email=row_dict.get("customer_email"),
                product_name=row_dict.get("product_name"),
                category=row_dict.get("category"),
                quantity=_safe_int(row_dict.get("quantity")),
                unit_price=_safe_float(row_dict.get("unit_price")),
                total_amount=_safe_float(row_dict.get("total_amount")),
                discount=_safe_float(row_dict.get("discount"), 0.0),
                payment_method=row_dict.get("payment_method"),
                order_date=row_dict.get("order_date"),
                ship_date=row_dict.get("ship_date"),
                region=row_dict.get("region"),
                salesperson=row_dict.get("salesperson"),
                status=row_dict.get("status"),
                record_status=RecordStatus.ACTIVE,
                checksum=chk,
                source_file=filename,
            )
            db.add(record)
            ingested += 1

        db.flush()

        # lineage log
        db.add(DataLineage(
            operation="ingest",
            entity_type="upload_session",
            entity_id=session.id,
            extra_metadata=json.dumps({"ingested": ingested, "skipped": skipped, "errors": len(errors)}),
        ))

        session.ingested_rows = ingested
        session.skipped_rows = skipped
        session.status = "completed"
        session.completed_at = datetime.utcnow()
        db.commit()
        db.refresh(session)

    except Exception as exc:
        db.rollback()
        session.status = "failed"
        session.error_message = str(exc)
        db.commit()
        errors.append({"row": None, "error": str(exc)})

    return session, errors


def _safe_int(val, default=None):
    try:
        return int(float(val)) if val is not None else default
    except (ValueError, TypeError):
        return default


def _safe_float(val, default=None):
    try:
        return float(val) if val is not None else default
    except (ValueError, TypeError):
        return default
