"""Incremental merge schema: merge_batches, staging_records, golden_records, quarantine_records.

Revision ID: 002_incremental_merge_schema
Revises: 001_initial_tables
Create Date: 2026-11-24 23:15:00.000000

"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


# revision identifiers, used by Alembic.
revision: str = "002_incremental_merge_schema"
down_revision: Union[str, None] = "001_initial_tables"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # ── 1. Create merge_batches table ─────────────────────────────────────────
    op.create_table(
        "merge_batches",
        sa.Column("id", sa.Integer(), sa.Identity(always=True), nullable=False),
        sa.Column("batch_uuid", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("source_name", sa.String(length=255), nullable=False),
        sa.Column("source_checksum", sa.String(length=64), nullable=False),
        sa.Column("processing_config_hash", sa.String(length=64), nullable=False),
        sa.Column("status", sa.String(length=30), server_default="STAGED", nullable=False),
        sa.Column("total_records", sa.Integer(), server_default="0", nullable=False),
        sa.Column("inserted_count", sa.Integer(), server_default="0", nullable=False),
        sa.Column("updated_count", sa.Integer(), server_default="0", nullable=False),
        sa.Column("quarantined_count", sa.Integer(), server_default="0", nullable=False),
        sa.Column("skipped_count", sa.Integer(), server_default="0", nullable=False),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column("execution_time_ms", sa.Integer(), nullable=True),
        sa.Column("started_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_by", sa.String(length=100), server_default="system", nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.CheckConstraint(
            "status != 'COMPLETED' OR (total_records = inserted_count + updated_count + quarantined_count + skipped_count)",
            name="chk_batch_counts_match"
        ),
        sa.CheckConstraint(
            "total_records >= 0 AND inserted_count >= 0 AND updated_count >= 0 AND quarantined_count >= 0 AND skipped_count >= 0",
            name="chk_batch_counts_non_negative"
        ),
        sa.UniqueConstraint("source_name", "source_checksum", "processing_config_hash", name="uq_batch_source_config_hash"),
        sa.UniqueConstraint("batch_uuid", name="uq_merge_batches_batch_uuid"),
    )
    op.create_index(op.f("ix_merge_batches_id"), "merge_batches", ["id"], unique=False)
    op.create_index(op.f("ix_merge_batches_batch_uuid"), "merge_batches", ["batch_uuid"], unique=False)
    op.create_index(op.f("ix_merge_batches_source_checksum"), "merge_batches", ["source_checksum"], unique=False)
    op.create_index(op.f("ix_merge_batches_status"), "merge_batches", ["status"], unique=False)

    # ── 2. Create staging_records table ───────────────────────────────────────
    op.create_table(
        "staging_records",
        sa.Column("id", sa.BigInteger(), sa.Identity(always=True), nullable=False),
        sa.Column("batch_id", sa.Integer(), nullable=False),
        sa.Column("source_row_num", sa.Integer(), nullable=False),
        sa.Column("order_id", sa.String(length=100), nullable=True),
        sa.Column("customer_name", sa.String(length=255), nullable=True),
        sa.Column("customer_email", sa.String(length=255), nullable=True),
        sa.Column("product_name", sa.String(length=255), nullable=True),
        sa.Column("category", sa.String(length=100), nullable=True),
        sa.Column("quantity", sa.Integer(), nullable=True),
        sa.Column("unit_price", sa.Numeric(precision=12, scale=2), nullable=True),
        sa.Column("total_amount", sa.Numeric(precision=12, scale=2), nullable=True),
        sa.Column("discount", sa.Numeric(precision=5, scale=2), server_default="0.00", nullable=True),
        sa.Column("payment_method", sa.String(length=50), nullable=True),
        sa.Column("order_date", sa.Date(), nullable=True),
        sa.Column("ship_date", sa.Date(), nullable=True),
        sa.Column("region", sa.String(length=100), nullable=True),
        sa.Column("salesperson", sa.String(length=255), nullable=True),
        sa.Column("status", sa.String(length=50), server_default="pending", nullable=True),
        sa.Column("source_updated_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("raw_payload", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("row_checksum", sa.String(length=64), nullable=False),
        sa.Column("validation_status", sa.String(length=40), server_default="PENDING", nullable=False),
        sa.Column("validation_error", sa.Text(), nullable=True),
        sa.Column("staged_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["batch_id"], ["merge_batches.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("batch_id", "source_row_num", name="uq_staging_batch_row"),
        sa.UniqueConstraint("id", "batch_id", name="uq_staging_id_batch"),
    )
    op.create_index(op.f("ix_staging_records_id"), "staging_records", ["id"], unique=False)
    op.create_index(op.f("ix_staging_records_batch_id"), "staging_records", ["batch_id"], unique=False)
    op.create_index(op.f("ix_staging_records_order_id"), "staging_records", ["order_id"], unique=False)
    op.create_index(op.f("ix_staging_records_row_checksum"), "staging_records", ["row_checksum"], unique=False)
    op.create_index(op.f("ix_staging_records_validation_status"), "staging_records", ["validation_status"], unique=False)

    # ── 3. Create golden_records table ────────────────────────────────────────
    op.create_table(
        "golden_records",
        sa.Column("id", sa.Integer(), sa.Identity(always=True), nullable=False),
        sa.Column("order_id", sa.String(length=100), nullable=False),
        sa.Column("customer_name", sa.String(length=255), nullable=True),
        sa.Column("customer_email", sa.String(length=255), nullable=True),
        sa.Column("product_name", sa.String(length=255), nullable=True),
        sa.Column("category", sa.String(length=100), nullable=True),
        sa.Column("quantity", sa.Integer(), nullable=True),
        sa.Column("unit_price", sa.Numeric(precision=12, scale=2), nullable=True),
        sa.Column("total_amount", sa.Numeric(precision=12, scale=2), nullable=True),
        sa.Column("discount", sa.Numeric(precision=5, scale=2), server_default="0.00", nullable=True),
        sa.Column("payment_method", sa.String(length=50), nullable=True),
        sa.Column("order_date", sa.Date(), nullable=True),
        sa.Column("ship_date", sa.Date(), nullable=True),
        sa.Column("region", sa.String(length=100), nullable=True),
        sa.Column("salesperson", sa.String(length=255), nullable=True),
        sa.Column("status", sa.String(length=50), server_default="pending", nullable=False),
        sa.Column("record_status", sa.String(length=20), server_default="active", nullable=False),
        sa.Column("record_version", sa.Integer(), server_default="1", nullable=False),
        sa.Column("row_checksum", sa.String(length=64), nullable=False),
        sa.Column("source_updated_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("last_batch_id", sa.Integer(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["last_batch_id"], ["merge_batches.id"]),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("order_id", name="uq_golden_records_order_id"),
        sa.CheckConstraint("record_version >= 1", name="chk_golden_version_positive"),
    )
    op.create_index(op.f("ix_golden_records_id"), "golden_records", ["id"], unique=False)
    op.create_index(op.f("ix_golden_records_order_id"), "golden_records", ["order_id"], unique=True)
    op.create_index(op.f("ix_golden_records_row_checksum"), "golden_records", ["row_checksum"], unique=False)
    op.create_index(op.f("ix_golden_records_order_date"), "golden_records", ["order_date"], unique=False)
    op.create_index(op.f("ix_golden_records_last_batch_id"), "golden_records", ["last_batch_id"], unique=False)

    # ── 4. Create quarantine_records table ────────────────────────────────────
    op.create_table(
        "quarantine_records",
        sa.Column("id", sa.Integer(), sa.Identity(always=True), nullable=False),
        sa.Column("batch_id", sa.Integer(), nullable=False),
        sa.Column("staging_id", sa.BigInteger(), nullable=False),
        sa.Column("order_id", sa.String(length=100), nullable=True),
        sa.Column("quarantine_reason", sa.String(length=50), nullable=False),
        sa.Column("severity", sa.String(length=20), server_default="WARNING", nullable=False),
        sa.Column("conflict_details", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("raw_payload", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("resolution_status", sa.String(length=30), server_default="PENDING", nullable=False),
        sa.Column("resolved_by", sa.String(length=100), nullable=True),
        sa.Column("resolved_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("resolution_notes", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.ForeignKeyConstraint(["batch_id"], ["merge_batches.id"]),
        sa.UniqueConstraint("batch_id", "staging_id", name="uq_quarantine_batch_staging"),
        sa.ForeignKeyConstraint(
            ["staging_id", "batch_id"],
            ["staging_records.id", "staging_records.batch_id"],
            name="fk_quarantine_staging_batch",
            ondelete="CASCADE",
        ),
    )
    op.create_index(op.f("ix_quarantine_records_id"), "quarantine_records", ["id"], unique=False)
    op.create_index(op.f("ix_quarantine_records_batch_id"), "quarantine_records", ["batch_id"], unique=False)
    op.create_index(op.f("ix_quarantine_records_staging_id"), "quarantine_records", ["staging_id"], unique=False)
    op.create_index(op.f("ix_quarantine_records_order_id"), "quarantine_records", ["order_id"], unique=False)
    op.create_index(op.f("ix_quarantine_records_quarantine_reason"), "quarantine_records", ["quarantine_reason"], unique=False)
    op.create_index(op.f("ix_quarantine_records_resolution_status"), "quarantine_records", ["resolution_status"], unique=False)

    # ── 5. Add additive columns to existing data_lineage table ────────────────
    op.add_column("data_lineage", sa.Column("batch_id", sa.Integer(), nullable=True))
    op.add_column("data_lineage", sa.Column("staging_id", sa.BigInteger(), nullable=True))
    op.add_column("data_lineage", sa.Column("golden_id", sa.Integer(), nullable=True))
    op.add_column("data_lineage", sa.Column("change_type", sa.String(length=50), nullable=True))
    op.add_column("data_lineage", sa.Column("attribute_diff", postgresql.JSONB(astext_type=sa.Text()), nullable=True))
    op.create_foreign_key("fk_data_lineage_batch_id", "data_lineage", "merge_batches", ["batch_id"], ["id"])
    op.create_index(op.f("ix_data_lineage_batch_id"), "data_lineage", ["batch_id"], unique=False)


def downgrade() -> None:
    # ── 5. Remove additive columns from data_lineage ─────────────────────────
    op.drop_index(op.f("ix_data_lineage_batch_id"), table_name="data_lineage")
    op.drop_constraint("fk_data_lineage_batch_id", "data_lineage", type_="foreignkey")
    op.drop_column("data_lineage", "attribute_diff")
    op.drop_column("data_lineage", "change_type")
    op.drop_column("data_lineage", "golden_id")
    op.drop_column("data_lineage", "staging_id")
    op.drop_column("data_lineage", "batch_id")

    # ── 4. Drop quarantine_records ───────────────────────────────────────────
    op.drop_index(op.f("ix_quarantine_records_resolution_status"), table_name="quarantine_records")
    op.drop_index(op.f("ix_quarantine_records_quarantine_reason"), table_name="quarantine_records")
    op.drop_index(op.f("ix_quarantine_records_order_id"), table_name="quarantine_records")
    op.drop_index(op.f("ix_quarantine_records_staging_id"), table_name="quarantine_records")
    op.drop_index(op.f("ix_quarantine_records_batch_id"), table_name="quarantine_records")
    op.drop_index(op.f("ix_quarantine_records_id"), table_name="quarantine_records")
    op.drop_table("quarantine_records")

    # ── 3. Drop golden_records ────────────────────────────────────────────────
    op.drop_index(op.f("ix_golden_records_last_batch_id"), table_name="golden_records")
    op.drop_index(op.f("ix_golden_records_order_date"), table_name="golden_records")
    op.drop_index(op.f("ix_golden_records_row_checksum"), table_name="golden_records")
    op.drop_index(op.f("ix_golden_records_order_id"), table_name="golden_records")
    op.drop_index(op.f("ix_golden_records_id"), table_name="golden_records")
    op.drop_table("golden_records")

    # ── 2. Drop staging_records ───────────────────────────────────────────────
    op.drop_index(op.f("ix_staging_records_validation_status"), table_name="staging_records")
    op.drop_index(op.f("ix_staging_records_row_checksum"), table_name="staging_records")
    op.drop_index(op.f("ix_staging_records_order_id"), table_name="staging_records")
    op.drop_index(op.f("ix_staging_records_batch_id"), table_name="staging_records")
    op.drop_index(op.f("ix_staging_records_id"), table_name="staging_records")
    op.drop_table("staging_records")

    # ── 1. Drop merge_batches ─────────────────────────────────────────────────
    op.drop_index(op.f("ix_merge_batches_status"), table_name="merge_batches")
    op.drop_index(op.f("ix_merge_batches_source_checksum"), table_name="merge_batches")
    op.drop_index(op.f("ix_merge_batches_batch_uuid"), table_name="merge_batches")
    op.drop_index(op.f("ix_merge_batches_id"), table_name="merge_batches")
    op.drop_table("merge_batches")
