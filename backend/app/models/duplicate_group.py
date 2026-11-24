"""Model representing a group of duplicate records sharing the same order_id."""
from sqlalchemy import Column, Integer, String, DateTime, Text, Float
from sqlalchemy.sql import func
from ..core.database import Base


class DuplicateGroup(Base):
    __tablename__ = "duplicate_groups"

    id = Column(Integer, primary_key=True, index=True)
    order_id = Column(String(100), index=True, nullable=False)
    record_count = Column(Integer, default=0)
    survivor_record_id = Column(Integer, nullable=True)

    # Classification
    classification = Column(String(50), default="unclassified")
    # exact_duplicate | field_conflict | stale_duplicate | business_reorder
    confidence_score = Column(Float, default=0.0)
    evidence = Column(Text, nullable=True)           # JSON string of evidence details
    recommendation = Column(Text, nullable=True)

    # Repair
    repair_status = Column(String(20), default="pending")
    # pending | previewed | confirmed | repaired
    repaired_at = Column(DateTime(timezone=True), nullable=True)

    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
