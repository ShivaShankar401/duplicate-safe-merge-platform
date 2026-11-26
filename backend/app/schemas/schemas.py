"""Pydantic schemas for API requests/responses."""
from pydantic import BaseModel, EmailStr, Field, ConfigDict
from typing import Optional, List, Any
from datetime import datetime


# ── Upload ──────────────────────────────────────────────────────────────────

class UploadSessionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    filename: str
    total_rows: int
    ingested_rows: int
    skipped_rows: int
    status: str
    created_at: datetime


# ── Record ───────────────────────────────────────────────────────────────────

class RecordBase(BaseModel):
    order_id: str
    customer_name: Optional[str] = None
    customer_email: Optional[str] = None
    product_name: Optional[str] = None
    category: Optional[str] = None
    quantity: Optional[int] = None
    unit_price: Optional[float] = None
    total_amount: Optional[float] = None
    discount: Optional[float] = 0.0
    payment_method: Optional[str] = None
    order_date: Optional[str] = None
    ship_date: Optional[str] = None
    region: Optional[str] = None
    salesperson: Optional[str] = None
    status: Optional[str] = None


class RecordResponse(RecordBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    upload_session_id: Optional[int]
    row_number: Optional[int]
    record_status: str
    is_survivor: bool
    duplicate_group_id: Optional[int]
    checksum: Optional[str]
    source_file: Optional[str]
    ingested_at: Optional[datetime]


# ── Duplicate Group ───────────────────────────────────────────────────────────

class DuplicateGroupResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    order_id: str
    record_count: int
    survivor_record_id: Optional[int]
    classification: str
    confidence_score: float
    evidence: Optional[str]
    recommendation: Optional[str]
    repair_status: str
    created_at: Optional[datetime]


class RepairPreviewResponse(BaseModel):
    group_id: int
    order_id: str
    survivor: RecordResponse
    duplicates: List[RecordResponse]
    action: str
    classification: str


class RepairConfirmRequest(BaseModel):
    group_ids: List[int]


# ── Dashboard ─────────────────────────────────────────────────────────────────

class DashboardStats(BaseModel):
    total_records: int
    duplicate_groups: int
    duplicate_records: int
    repaired_records: int
    active_records: int
    pending_repair: int
    upload_sessions: int
    last_updated: datetime


# ── Health ────────────────────────────────────────────────────────────────────

class HealthResponse(BaseModel):
    status: str
    version: str
    app_name: str
    database: str
    database_type: Optional[str] = "PostgreSQL"
    database_name: Optional[str] = None
    server_version: Optional[str] = None
    timestamp: datetime
