"""Initial PostgreSQL schema for duplicate-safe merge platform.

Revision ID: 001_initial_tables
Revises: 
Create Date: 2026-11-23 23:00:00.000000

"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "001_initial_tables"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # ── 1. Upload Sessions Table ─────────────────────────────────────────────
    op.create_table(
        "upload_sessions",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("filename", sa.String(length=255), nullable=False),
        sa.Column("file_size_bytes", sa.Integer(), server_default="0", nullable=True),
        sa.Column("total_rows", sa.Integer(), server_default="0", nullable=True),
        sa.Column("ingested_rows", sa.Integer(), server_default="0", nullable=True),
        sa.Column("skipped_rows", sa.Integer(), server_default="0", nullable=True),
        sa.Column("status", sa.String(length=20), server_default="processing", nullable=True),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=True),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_upload_sessions_id"), "upload_sessions", ["id"], unique=False)

    # ── 2. Duplicate Groups Table ────────────────────────────────────────────
    op.create_table(
        "duplicate_groups",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("order_id", sa.String(length=100), nullable=False),
        sa.Column("record_count", sa.Integer(), server_default="0", nullable=True),
        sa.Column("survivor_record_id", sa.Integer(), nullable=True),
        sa.Column("classification", sa.String(length=50), server_default="unclassified", nullable=True),
        sa.Column("confidence_score", sa.Float(), server_default="0.0", nullable=True),
        sa.Column("evidence", sa.Text(), nullable=True),
        sa.Column("recommendation", sa.Text(), nullable=True),
        sa.Column("repair_status", sa.String(length=20), server_default="pending", nullable=True),
        sa.Column("repaired_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=True),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=True),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_duplicate_groups_id"), "duplicate_groups", ["id"], unique=False)
    op.create_index(op.f("ix_duplicate_groups_order_id"), "duplicate_groups", ["order_id"], unique=False)

    # ── 3. Records Table ─────────────────────────────────────────────────────
    op.create_table(
        "records",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("upload_session_id", sa.Integer(), nullable=True),
        sa.Column("row_number", sa.Integer(), nullable=True),
        sa.Column("order_id", sa.String(length=100), nullable=False),
        sa.Column("customer_name", sa.String(length=255), nullable=True),
        sa.Column("customer_email", sa.String(length=255), nullable=True),
        sa.Column("product_name", sa.String(length=255), nullable=True),
        sa.Column("category", sa.String(length=100), nullable=True),
        sa.Column("quantity", sa.Integer(), nullable=True),
        sa.Column("unit_price", sa.Float(), nullable=True),
        sa.Column("total_amount", sa.Float(), nullable=True),
        sa.Column("discount", sa.Float(), server_default="0.0", nullable=True),
        sa.Column("payment_method", sa.String(length=50), nullable=True),
        sa.Column("order_date", sa.String(length=50), nullable=True),
        sa.Column("ship_date", sa.String(length=50), nullable=True),
        sa.Column("region", sa.String(length=100), nullable=True),
        sa.Column("salesperson", sa.String(length=255), nullable=True),
        sa.Column("status", sa.String(length=50), server_default="pending", nullable=True),
        sa.Column("record_status", sa.String(length=20), server_default="active", nullable=True),
        sa.Column("is_survivor", sa.Boolean(), server_default=sa.text("false"), nullable=True),
        sa.Column("duplicate_group_id", sa.Integer(), nullable=True),
        sa.Column("checksum", sa.String(length=64), nullable=True),
        sa.Column("source_file", sa.String(length=255), nullable=True),
        sa.Column("ingested_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=True),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_records_id"), "records", ["id"], unique=False)
    op.create_index(op.f("ix_records_order_id"), "records", ["order_id"], unique=False)
    op.create_index(op.f("ix_records_upload_session_id"), "records", ["upload_session_id"], unique=False)
    op.create_index(op.f("ix_records_duplicate_group_id"), "records", ["duplicate_group_id"], unique=False)
    op.create_index(op.f("ix_records_checksum"), "records", ["checksum"], unique=False)

    # ── 4. Data Lineage Table ────────────────────────────────────────────────
    op.create_table(
        "data_lineage",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("operation", sa.String(length=50), nullable=False),
        sa.Column("entity_type", sa.String(length=50), nullable=True),
        sa.Column("entity_id", sa.Integer(), nullable=True),
        sa.Column("order_id", sa.String(length=100), nullable=True),
        sa.Column("before_state", sa.Text(), nullable=True),
        sa.Column("after_state", sa.Text(), nullable=True),
        sa.Column("actor", sa.String(length=100), server_default="system", nullable=True),
        sa.Column("extra_metadata", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=True),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_data_lineage_id"), "data_lineage", ["id"], unique=False)
    op.create_index(op.f("ix_data_lineage_order_id"), "data_lineage", ["order_id"], unique=False)


def downgrade() -> None:
    op.drop_index(op.f("ix_data_lineage_order_id"), table_name="data_lineage")
    op.drop_index(op.f("ix_data_lineage_id"), table_name="data_lineage")
    op.drop_table("data_lineage")

    op.drop_index(op.f("ix_records_checksum"), table_name="records")
    op.drop_index(op.f("ix_records_duplicate_group_id"), table_name="records")
    op.drop_index(op.f("ix_records_upload_session_id"), table_name="records")
    op.drop_index(op.f("ix_records_order_id"), table_name="records")
    op.drop_index(op.f("ix_records_id"), table_name="records")
    op.drop_table("records")

    op.drop_index(op.f("ix_duplicate_groups_order_id"), table_name="duplicate_groups")
    op.drop_index(op.f("ix_duplicate_groups_id"), table_name="duplicate_groups")
    op.drop_table("duplicate_groups")

    op.drop_index(op.f("ix_upload_sessions_id"), table_name="upload_sessions")
    op.drop_table("upload_sessions")
