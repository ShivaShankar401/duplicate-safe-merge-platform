"""SQLAlchemy model for raw staged incremental records."""
from sqlalchemy import (
    Column, Integer, BigInteger, String, Numeric, Date, DateTime, Text,
    ForeignKey, UniqueConstraint
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.sql import func
from ..core.database import Base


class StagingRecord(Base):
    __tablename__ = "staging_records"

    id = Column(BigInteger, primary_key=True, index=True)
    batch_id = Column(
        Integer,
        ForeignKey("merge_batches.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )
    source_row_num = Column(Integer, nullable=False)

    # Parsed fields are strictly nullable to tolerate malformed rows
    order_id = Column(String(100), nullable=True, index=True)
    customer_name = Column(String(255), nullable=True)
    customer_email = Column(String(255), nullable=True)
    product_name = Column(String(255), nullable=True)
    category = Column(String(100), nullable=True)
    quantity = Column(Integer, nullable=True)
    unit_price = Column(Numeric(12, 2), nullable=True)
    total_amount = Column(Numeric(12, 2), nullable=True)
    discount = Column(Numeric(5, 2), default=0.00, nullable=True)
    payment_method = Column(String(50), nullable=True)
    order_date = Column(Date, nullable=True)
    ship_date = Column(Date, nullable=True)
    region = Column(String(100), nullable=True)
    salesperson = Column(String(255), nullable=True)
    status = Column(String(50), default="pending", nullable=True)
    source_updated_at = Column(DateTime(timezone=True), nullable=True)

    # Raw payload snapshot & platform metadata
    raw_payload = Column(JSONB, nullable=False)
    row_checksum = Column(String(64), nullable=False, index=True)

    validation_status = Column(String(40), default="PENDING", nullable=False, index=True)
    validation_error = Column(Text, nullable=True)
    staged_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    __table_args__ = (
        UniqueConstraint("batch_id", "source_row_num", name="uq_staging_batch_row"),
        # Unique constraint on (id, batch_id) to support composite FK from quarantine_records
        UniqueConstraint("id", "batch_id", name="uq_staging_id_batch"),
    )
