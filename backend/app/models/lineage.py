"""Data lineage tracking – every mutation is logged here."""
from sqlalchemy import Column, Integer, BigInteger, String, DateTime, Text, ForeignKey
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.sql import func
from ..core.database import Base


class DataLineage(Base):
    __tablename__ = "data_lineage"

    # Phase 1 existing columns (100% preserved)
    id = Column(Integer, primary_key=True, index=True)
    operation = Column(String(50), nullable=False)
    # ingest | detect | diagnose | preview | repair | export | merge | quarantine

    entity_type = Column(String(50))   # record | duplicate_group | golden_record | quarantine_record
    entity_id = Column(Integer)
    order_id = Column(String(100), index=True)
    before_state = Column(Text, nullable=True)   # JSON snapshot
    after_state = Column(Text, nullable=True)    # JSON snapshot
    actor = Column(String(100), default="system")
    extra_metadata = Column(Text, nullable=True)  # extra JSON
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    # Phase 2 additive columns (strictly nullable for zero backward-compatibility break)
    batch_id = Column(Integer, ForeignKey("merge_batches.id"), nullable=True, index=True)
    staging_id = Column(BigInteger, nullable=True)
    golden_id = Column(Integer, nullable=True)
    change_type = Column(String(50), nullable=True)
    attribute_diff = Column(JSONB, nullable=True)
