"""SQLAlchemy model for incremental merge batches."""
import uuid
from sqlalchemy import (
    Column, Integer, String, DateTime, Text, CheckConstraint, UniqueConstraint
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.sql import func
from ..core.database import Base


class MergeBatch(Base):
    __tablename__ = "merge_batches"

    id = Column(Integer, primary_key=True, index=True)
    batch_uuid = Column(
        UUID(as_uuid=True),
        default=uuid.uuid4,
        unique=True,
        nullable=False,
        index=True
    )
    source_name = Column(String(255), nullable=False)
    source_checksum = Column(String(64), nullable=False, index=True)
    processing_config_hash = Column(String(64), nullable=False)
    status = Column(String(30), nullable=False, default="STAGED", index=True)

    # Metrics
    total_records = Column(Integer, nullable=False, default=0)
    inserted_count = Column(Integer, nullable=False, default=0)
    updated_count = Column(Integer, nullable=False, default=0)
    quarantined_count = Column(Integer, nullable=False, default=0)
    skipped_count = Column(Integer, nullable=False, default=0)

    error_message = Column(Text, nullable=True)
    execution_time_ms = Column(Integer, nullable=True)
    started_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    completed_at = Column(DateTime(timezone=True), nullable=True)
    created_by = Column(String(100), default="system", nullable=False)

    __table_args__ = (
        CheckConstraint(
            "status != 'COMPLETED' OR (total_records = inserted_count + updated_count + quarantined_count + skipped_count)",
            name="chk_batch_counts_match"
        ),
        CheckConstraint(
            "total_records >= 0 AND inserted_count >= 0 AND updated_count >= 0 AND quarantined_count >= 0 AND skipped_count >= 0",
            name="chk_batch_counts_non_negative"
        ),
        UniqueConstraint(
            "source_name", "source_checksum", "processing_config_hash",
            name="uq_batch_source_config_hash"
        ),
    )
