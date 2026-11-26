"""SQLAlchemy model for quarantined conflicting/ambiguous records."""
from sqlalchemy import (
    Column, Integer, BigInteger, String, DateTime, Text,
    ForeignKey, UniqueConstraint, ForeignKeyConstraint
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.sql import func
from ..core.database import Base


class QuarantineRecord(Base):
    __tablename__ = "quarantine_records"

    id = Column(Integer, primary_key=True, index=True)
    batch_id = Column(
        Integer,
        ForeignKey("merge_batches.id"),
        nullable=False,
        index=True
    )
    staging_id = Column(BigInteger, nullable=False, index=True)

    # Strictly nullable: malformed records may have missing order_id
    order_id = Column(String(100), nullable=True, index=True)

    quarantine_reason = Column(String(50), nullable=False, index=True)
    severity = Column(String(20), default="WARNING", nullable=False)
    conflict_details = Column(JSONB, nullable=False)
    raw_payload = Column(JSONB, nullable=False)

    resolution_status = Column(String(30), default="PENDING", nullable=False, index=True)
    resolved_by = Column(String(100), nullable=True)
    resolved_at = Column(DateTime(timezone=True), nullable=True)
    resolution_notes = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    __table_args__ = (
        UniqueConstraint("batch_id", "staging_id", name="uq_quarantine_batch_staging"),
        # Enforces that quarantine entries cannot reference staging records belonging to a different batch
        ForeignKeyConstraint(
            ["staging_id", "batch_id"],
            ["staging_records.id", "staging_records.batch_id"],
            name="fk_quarantine_staging_batch",
            ondelete="CASCADE"
        ),
    )
