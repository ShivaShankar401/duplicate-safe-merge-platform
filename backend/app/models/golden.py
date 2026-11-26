"""SQLAlchemy model for golden target production master records."""
from sqlalchemy import (
    Column, Integer, String, Numeric, Date, DateTime,
    ForeignKey, CheckConstraint
)
from sqlalchemy.sql import func
from ..core.database import Base


class GoldenRecord(Base):
    __tablename__ = "golden_records"

    id = Column(Integer, primary_key=True, index=True)

    # Strictly unique natural business key
    order_id = Column(String(100), nullable=False, unique=True, index=True)

    customer_name = Column(String(255), nullable=True)
    customer_email = Column(String(255), nullable=True)
    product_name = Column(String(255), nullable=True)
    category = Column(String(100), nullable=True)
    quantity = Column(Integer, nullable=True)
    unit_price = Column(Numeric(12, 2), nullable=True)
    total_amount = Column(Numeric(12, 2), nullable=True)
    discount = Column(Numeric(5, 2), default=0.00, nullable=True)
    payment_method = Column(String(50), nullable=True)
    order_date = Column(Date, nullable=True, index=True)
    ship_date = Column(Date, nullable=True)
    region = Column(String(100), nullable=True)
    salesperson = Column(String(255), nullable=True)
    status = Column(String(50), default="pending", nullable=False)

    record_status = Column(String(20), default="active", nullable=False)
    record_version = Column(Integer, default=1, nullable=False)
    row_checksum = Column(String(64), nullable=False, index=True)
    source_updated_at = Column(DateTime(timezone=True), nullable=True)

    last_batch_id = Column(
        Integer,
        ForeignKey("merge_batches.id"),
        nullable=False,
        index=True
    )
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False
    )

    __table_args__ = (
        CheckConstraint("record_version >= 1", name="chk_golden_version_positive"),
    )
