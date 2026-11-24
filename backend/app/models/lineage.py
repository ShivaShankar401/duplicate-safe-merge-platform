"""Data lineage tracking – every mutation is logged here."""
from sqlalchemy import Column, Integer, String, DateTime, Text, JSON
from sqlalchemy.sql import func
from ..core.database import Base


class DataLineage(Base):
    __tablename__ = "data_lineage"

    id = Column(Integer, primary_key=True, index=True)
    operation = Column(String(50), nullable=False)
    # ingest | detect | diagnose | preview | repair | export

    entity_type = Column(String(50))   # record | duplicate_group
    entity_id = Column(Integer)
    order_id = Column(String(100), index=True)
    before_state = Column(Text, nullable=True)   # JSON snapshot
    after_state = Column(Text, nullable=True)    # JSON snapshot
    actor = Column(String(100), default="system")
    extra_metadata = Column(Text, nullable=True)  # extra JSON (renamed: 'metadata' is reserved)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
