"""SQLAlchemy model for ingested order records."""
from sqlalchemy import Column, Integer, String, Float, DateTime, Boolean, Text, Enum
from sqlalchemy.sql import func
from ..core.database import Base
import enum


class RecordStatus(str, enum.Enum):
    ACTIVE = "active"
    DUPLICATE = "duplicate"
    REPAIRED = "repaired"
    ARCHIVED = "archived"


class Record(Base):
    __tablename__ = "records"

    id = Column(Integer, primary_key=True, index=True)
    upload_session_id = Column(Integer, index=True)
    row_number = Column(Integer)                     # original CSV row

    # Business fields
    order_id = Column(String(100), index=True, nullable=False)
    customer_name = Column(String(255))
    customer_email = Column(String(255))
    product_name = Column(String(255))
    category = Column(String(100))
    quantity = Column(Integer)
    unit_price = Column(Float)
    total_amount = Column(Float)
    discount = Column(Float, default=0.0)
    payment_method = Column(String(50))
    order_date = Column(String(50))
    ship_date = Column(String(50))
    region = Column(String(100))
    salesperson = Column(String(255))
    status = Column(String(50), default="pending")

    # Platform metadata
    record_status = Column(String(20), default=RecordStatus.ACTIVE)
    is_survivor = Column(Boolean, default=False)
    duplicate_group_id = Column(Integer, index=True, nullable=True)
    checksum = Column(String(64), index=True)        # SHA-256 of business fields
    source_file = Column(String(255))
    ingested_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    notes = Column(Text, nullable=True)
