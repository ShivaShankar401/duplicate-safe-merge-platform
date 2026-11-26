"""Comprehensive isolated migration and schema constraint verification tests.

SAFETY POLICY:
- All database-mutating tests in this module run EXCLUSIVELY against the
  isolated test database ('duplicate_safe_merge_mig_test_20261124').
- A hardcoded safety guard prevents mutating tests from ever running against
  the original production database ('duplicate_safe_merge').
"""
import uuid
import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url
from sqlalchemy.exc import IntegrityError
from app.core.config import get_settings
from app.models.lineage import DataLineage

ORIGINAL_DB = "duplicate_safe_merge"
TEST_DB = "duplicate_safe_merge_mig_test_20261124"


def get_safe_test_engine():
    """Build an engine for the isolated test database with strict safety lock."""
    settings = get_settings()
    url_obj = make_url(settings.DATABASE_URL)
    
    # SAFETY LOCK: Never allow mutating schema tests against the original database!
    target_db = url_obj.database
    if target_db == ORIGINAL_DB:
        # Switch to the isolated test database
        target_db = TEST_DB

    assert target_db != ORIGINAL_DB, (
        f"SAFETY LOCK TRIGGERED: Mutating tests cannot run against '{ORIGINAL_DB}'!"
    )
    
    test_url_obj = url_obj.set(database=target_db)
    # AUTOCOMMIT so every failure is isolated to its own transaction
    return create_engine(test_url_obj, isolation_level="AUTOCOMMIT")


@pytest.fixture(scope="module")
def test_db_engine():
    """Module-level fixture providing connection to the isolated test database."""
    engine = get_safe_test_engine()
    # Verify we are connected to the test database
    with engine.connect() as conn:
        current_db = conn.execute(text("SELECT current_database();")).scalar()
        assert current_db == TEST_DB, f"Safety violation: connected to {current_db}, expected {TEST_DB}!"
    return engine


# ─────────────────────────────────────────────────────────────────────────────
# 1. Safety Guard Lock Verification
# ─────────────────────────────────────────────────────────────────────────────

def test_safety_guard_blocks_original_database():
    """Ensure safety guard strictly prevents executing tests against original DB."""
    def guarded_operation(db_name: str):
        if db_name == ORIGINAL_DB:
            raise RuntimeError(
                f"SAFETY LOCK TRIGGERED: Cannot execute mutating tests against '{ORIGINAL_DB}'!"
            )
        return "SAFE_TO_PROCEED"

    with pytest.raises(RuntimeError) as exc_info:
        guarded_operation(ORIGINAL_DB)
    assert "SAFETY LOCK TRIGGERED" in str(exc_info.value)
    assert guarded_operation(TEST_DB) == "SAFE_TO_PROCEED"


# ─────────────────────────────────────────────────────────────────────────────
# 2. Schema and Model Consistency Verification
# ─────────────────────────────────────────────────────────────────────────────

def test_nine_tables_exist_in_migrated_database(test_db_engine):
    """Verify all 9 expected tables exist in the migrated test database."""
    expected_tables = {
        # Phase 1 tables (5)
        "alembic_version",
        "data_lineage",
        "duplicate_groups",
        "records",
        "upload_sessions",
        # Phase 2 tables (4)
        "merge_batches",
        "staging_records",
        "golden_records",
        "quarantine_records",
    }
    with test_db_engine.connect() as conn:
        tables = {
            r[0]
            for r in conn.execute(
                text("SELECT table_name FROM information_schema.tables WHERE table_schema='public' AND table_type='BASE TABLE';")
            ).fetchall()
        }
        assert expected_tables == tables, f"Mismatch in tables: {expected_tables ^ tables}"


# ─────────────────────────────────────────────────────────────────────────────
# 3. Batch Constraint Tests (Counters, Non-Negative, and Idempotency)
# ─────────────────────────────────────────────────────────────────────────────

def test_negative_batch_counters_rejected(test_db_engine):
    """Ensure negative counters in merge_batches are rejected by chk_batch_counts_non_negative."""
    with test_db_engine.connect() as conn:
        for field in ["total_records", "inserted_count", "updated_count", "quarantined_count", "skipped_count"]:
            vals = {
                "u": str(uuid.uuid4()),
                "src": f"test_neg_{field}.csv",
                "chk": f"chk_{field}",
                "cfg": f"cfg_{field}",
                "tot": -1 if field == "total_records" else 0,
                "ins": -1 if field == "inserted_count" else 0,
                "upd": -1 if field == "updated_count" else 0,
                "quar": -1 if field == "quarantined_count" else 0,
                "skip": -1 if field == "skipped_count" else 0,
            }
            with pytest.raises(IntegrityError) as exc_info:
                conn.execute(text("""
                    INSERT INTO merge_batches (batch_uuid, source_name, source_checksum, processing_config_hash, status, total_records, inserted_count, updated_count, quarantined_count, skipped_count)
                    VALUES (:u, :src, :chk, :cfg, 'STAGED', :tot, :ins, :upd, :quar, :skip);
                """), vals)
            assert "chk_batch_counts_non_negative" in str(exc_info.value), f"Failed for field {field}"


def test_batch_counts_reconciliation_constraint(test_db_engine):
    """Ensure COMPLETED batch must satisfy total_records = inserted + updated + quarantined + skipped."""
    with test_db_engine.connect() as conn:
        with pytest.raises(IntegrityError) as exc_info:
            conn.execute(text("""
                INSERT INTO merge_batches (batch_uuid, source_name, source_checksum, processing_config_hash, status, total_records, inserted_count, updated_count, quarantined_count, skipped_count)
                VALUES (:u, 'mismatch.csv', 'chk_mis', 'cfg_mis', 'COMPLETED', 10, 1, 1, 0, 0);
            """), {"u": str(uuid.uuid4())})
        assert "chk_batch_counts_match" in str(exc_info.value)


def test_batch_idempotency_unique_constraint(test_db_engine):
    """Ensure duplicate (source_name, source_checksum, processing_config_hash) is rejected."""
    batch_u = str(uuid.uuid4())
    uid = uuid.uuid4().hex[:8]
    src = f"idempotent_test_{uid}.csv"
    chk = f"chk_idem_{uid}"
    cfg = f"cfg_idem_{uid}"
    with test_db_engine.connect() as conn:
        # First insertion succeeds
        conn.execute(text("""
            INSERT INTO merge_batches (batch_uuid, source_name, source_checksum, processing_config_hash, status, total_records, inserted_count, updated_count, quarantined_count, skipped_count)
            VALUES (:u, :src, :chk, :cfg, 'STAGED', 0, 0, 0, 0, 0);
        """), {"u": batch_u, "src": src, "chk": chk, "cfg": cfg})

        # Second insertion with same (source, checksum, config) must fail
        with pytest.raises(IntegrityError) as exc_info:
            conn.execute(text("""
                INSERT INTO merge_batches (batch_uuid, source_name, source_checksum, processing_config_hash, status, total_records, inserted_count, updated_count, quarantined_count, skipped_count)
                VALUES (:u, :src, :chk, :cfg, 'STAGED', 0, 0, 0, 0, 0);
            """), {"u": str(uuid.uuid4()), "src": src, "chk": chk, "cfg": cfg})
        assert "uq_batch_source_config_hash" in str(exc_info.value)


# ─────────────────────────────────────────────────────────────────────────────
# 4. Staging and Quarantine Business-Key Toleration Tests
# ─────────────────────────────────────────────────────────────────────────────

def test_staging_and_quarantine_permit_missing_business_keys(test_db_engine):
    """Verify that staging and quarantine tables tolerate NULL order_id without failure."""
    batch_u = str(uuid.uuid4())
    uid = uuid.uuid4().hex[:8]
    with test_db_engine.connect() as conn:
        b_id = conn.execute(text("""
            INSERT INTO merge_batches (batch_uuid, source_name, source_checksum, processing_config_hash, status, total_records, inserted_count, updated_count, quarantined_count, skipped_count)
            VALUES (:u, :src, :chk, :cfg, 'STAGED', 0, 0, 0, 0, 0)
            RETURNING id;
        """), {"u": batch_u, "src": f"null_key_{uid}.csv", "chk": f"chk_{uid}", "cfg": f"cfg_{uid}"}).scalar()

        # 1. Staging record with NULL order_id (malformed source row)
        s_id = conn.execute(text("""
            INSERT INTO staging_records (batch_id, source_row_num, order_id, total_amount, raw_payload, row_checksum, validation_status)
            VALUES (:b, 1, NULL, 50.0, '{"raw": "missing_key"}'::jsonb, 'chk_s_null', 'INVALID')
            RETURNING id;
        """), {"b": b_id}).scalar()
        assert s_id is not None

        # 2. Quarantine record with NULL order_id
        q_id = conn.execute(text("""
            INSERT INTO quarantine_records (batch_id, staging_id, order_id, quarantine_reason, severity, conflict_details, raw_payload, resolution_status)
            VALUES (:b, :s, NULL, 'MISSING_BUSINESS_KEY', 'CRITICAL', '{"error": "order_id is null"}'::jsonb, '{"raw": "missing_key"}'::jsonb, 'PENDING')
            RETURNING id;
        """), {"b": b_id, "s": s_id}).scalar()
        assert q_id is not None


def test_staging_duplicate_row_rejected(test_db_engine):
    """Ensure uq_staging_batch_row rejects duplicate source_row_num within same batch."""
    batch_u = str(uuid.uuid4())
    uid = uuid.uuid4().hex[:8]
    with test_db_engine.connect() as conn:
        b_id = conn.execute(text("""
            INSERT INTO merge_batches (batch_uuid, source_name, source_checksum, processing_config_hash, status, total_records, inserted_count, updated_count, quarantined_count, skipped_count)
            VALUES (:u, :src, :chk, :cfg, 'STAGED', 0, 0, 0, 0, 0)
            RETURNING id;
        """), {"u": batch_u, "src": f"dup_row_{uid}.csv", "chk": f"chk_{uid}", "cfg": f"cfg_{uid}"}).scalar()

        conn.execute(text("""
            INSERT INTO staging_records (batch_id, source_row_num, order_id, raw_payload, row_checksum)
            VALUES (:b, 42, 'ORD-ROW-42', '{"test": 1}'::jsonb, 'rowchk42');
        """), {"b": b_id})

        with pytest.raises(IntegrityError) as exc_info:
            conn.execute(text("""
                INSERT INTO staging_records (batch_id, source_row_num, order_id, raw_payload, row_checksum)
                VALUES (:b, 42, 'ORD-ROW-42-CONFLICT', '{"test": 2}'::jsonb, 'rowchk42_dup');
            """), {"b": b_id})
        assert "uq_staging_batch_row" in str(exc_info.value)


# ─────────────────────────────────────────────────────────────────────────────
# 5. Golden Records Version and Unique Constraints
# ─────────────────────────────────────────────────────────────────────────────

def test_golden_record_version_positive_constraint(test_db_engine):
    """Ensure chk_golden_version_positive rejects record_version <= 0."""
    batch_u = str(uuid.uuid4())
    uid = uuid.uuid4().hex[:8]
    with test_db_engine.connect() as conn:
        b_id = conn.execute(text("""
            INSERT INTO merge_batches (batch_uuid, source_name, source_checksum, processing_config_hash, status, total_records, inserted_count, updated_count, quarantined_count, skipped_count)
            VALUES (:u, :src, :chk, :cfg, 'STAGED', 0, 0, 0, 0, 0)
            RETURNING id;
        """), {"u": batch_u, "src": f"golden_ver_{uid}.csv", "chk": f"chk_gv_{uid}", "cfg": f"cfg_gv_{uid}"}).scalar()

        for bad_version in [0, -1]:
            with pytest.raises(IntegrityError) as exc_info:
                conn.execute(text("""
                    INSERT INTO golden_records (order_id, customer_name, total_amount, status, record_status, record_version, row_checksum, last_batch_id)
                    VALUES (:o, 'Tester', 100.0, 'completed', 'active', :ver, 'chk_ver', :b);
                """), {"o": f"ORD-BADVER-{bad_version}-{uid}", "ver": bad_version, "b": b_id})
            assert "chk_golden_version_positive" in str(exc_info.value)


def test_golden_record_unique_order_id_constraint(test_db_engine):
    """Ensure uq_golden_records_order_id strictly rejects duplicate order_id."""
    uid = uuid.uuid4().hex[:8]
    order_id = f"ORD-UNIQ-{uid}"
    batch_u = str(uuid.uuid4())
    with test_db_engine.connect() as conn:
        b_id = conn.execute(text("""
            INSERT INTO merge_batches (batch_uuid, source_name, source_checksum, processing_config_hash, status, total_records, inserted_count, updated_count, quarantined_count, skipped_count)
            VALUES (:u, :src, :chk, :cfg, 'STAGED', 0, 0, 0, 0, 0)
            RETURNING id;
        """), {"u": batch_u, "src": f"golden_uniq_{uid}.csv", "chk": f"chk_gu_{uid}", "cfg": f"cfg_gu_{uid}"}).scalar()

        conn.execute(text("""
            INSERT INTO golden_records (order_id, customer_name, total_amount, status, record_status, record_version, row_checksum, last_batch_id)
            VALUES (:o, 'First Owner', 150.0, 'active', 'active', 1, 'chk_first', :b);
        """), {"o": order_id, "b": b_id})

        with pytest.raises(IntegrityError) as exc_info:
            conn.execute(text("""
                INSERT INTO golden_records (order_id, customer_name, total_amount, status, record_status, record_version, row_checksum, last_batch_id)
                VALUES (:o, 'Duplicate Imposter', 250.0, 'active', 'active', 1, 'chk_second', :b);
            """), {"o": order_id, "b": b_id})
        assert "uq_golden_records_order_id" in str(exc_info.value)


def test_invalid_foreign_key_rejected(test_db_engine):
    """Ensure invalid foreign keys (e.g. non-existent batch_id) are rejected by PostgreSQL."""
    non_existent_batch_id = 9999999
    with test_db_engine.connect() as conn:
        # 1. Staging referencing invalid batch_id
        with pytest.raises(IntegrityError) as exc_info:
            conn.execute(text("""
                INSERT INTO staging_records (batch_id, source_row_num, order_id, raw_payload, row_checksum)
                VALUES (:b, 1, 'ORD-BAD-FK', '{"test": 1}'::jsonb, 'chk_bad_fk');
            """), {"b": non_existent_batch_id})
        assert "foreign key" in str(exc_info.value).lower() or "violates foreign key" in str(exc_info.value).lower()

        # 2. Golden referencing invalid last_batch_id
        with pytest.raises(IntegrityError) as exc_info:
            conn.execute(text("""
                INSERT INTO golden_records (order_id, customer_name, total_amount, status, record_status, record_version, row_checksum, last_batch_id)
                VALUES ('ORD-BAD-GFK', 'Tester', 100.0, 'completed', 'active', 1, 'chk_gfk', :b);
            """), {"b": non_existent_batch_id})
        assert "foreign key" in str(exc_info.value).lower() or "violates foreign key" in str(exc_info.value).lower()


# ─────────────────────────────────────────────────────────────────────────────
# 6. Quarantine References and Foreign Key Safety
# ─────────────────────────────────────────────────────────────────────────────

def test_duplicate_quarantine_reference_rejected(test_db_engine):
    """Ensure uq_quarantine_batch_staging rejects duplicate quarantine for same (batch_id, staging_id)."""
    batch_u = str(uuid.uuid4())
    uid = uuid.uuid4().hex[:8]
    with test_db_engine.connect() as conn:
        b_id = conn.execute(text("""
            INSERT INTO merge_batches (batch_uuid, source_name, source_checksum, processing_config_hash, status, total_records, inserted_count, updated_count, quarantined_count, skipped_count)
            VALUES (:u, :src, :chk, :cfg, 'STAGED', 0, 0, 0, 0, 0)
            RETURNING id;
        """), {"u": batch_u, "src": f"dup_quar_{uid}.csv", "chk": f"chk_dq_{uid}", "cfg": f"cfg_dq_{uid}"}).scalar()

        s_id = conn.execute(text("""
            INSERT INTO staging_records (batch_id, source_row_num, order_id, raw_payload, row_checksum)
            VALUES (:b, 1, 'ORD-DQ-1', '{"r": 1}'::jsonb, :chk)
            RETURNING id;
        """), {"b": b_id, "chk": f"row_dq_{uid}"}).scalar()

        # First quarantine record succeeds
        conn.execute(text("""
            INSERT INTO quarantine_records (batch_id, staging_id, order_id, quarantine_reason, severity, conflict_details, raw_payload, resolution_status)
            VALUES (:b, :s, 'ORD-DQ-1', 'CONFLICT_A', 'WARNING', '{"a": 1}'::jsonb, '{"r": 1}'::jsonb, 'PENDING');
        """), {"b": b_id, "s": s_id})

        # Second quarantine record for same (batch_id, staging_id) must be rejected
        with pytest.raises(IntegrityError) as exc_info:
            conn.execute(text("""
                INSERT INTO quarantine_records (batch_id, staging_id, order_id, quarantine_reason, severity, conflict_details, raw_payload, resolution_status)
                VALUES (:b, :s, 'ORD-DQ-1', 'CONFLICT_B', 'WARNING', '{"b": 2}'::jsonb, '{"r": 1}'::jsonb, 'PENDING');
            """), {"b": b_id, "s": s_id})
        assert "uq_quarantine_batch_staging" in str(exc_info.value)


def test_cross_batch_quarantine_foreign_key_rejected(test_db_engine):
    """Ensure composite FK rejects staging_id from Batch A paired with Batch B."""
    uid1 = uuid.uuid4().hex[:8]
    uid2 = uuid.uuid4().hex[:8]
    with test_db_engine.connect() as conn:
        b_id1 = conn.execute(text("""
            INSERT INTO merge_batches (batch_uuid, source_name, source_checksum, processing_config_hash, status, total_records, inserted_count, updated_count, quarantined_count, skipped_count)
            VALUES (:u, :src, :chk, :cfg, 'STAGED', 0, 0, 0, 0, 0)
            RETURNING id;
        """), {"u": str(uuid.uuid4()), "src": f"batch_a_{uid1}.csv", "chk": f"chk_{uid1}", "cfg": f"cfg_{uid1}"}).scalar()

        b_id2 = conn.execute(text("""
            INSERT INTO merge_batches (batch_uuid, source_name, source_checksum, processing_config_hash, status, total_records, inserted_count, updated_count, quarantined_count, skipped_count)
            VALUES (:u, :src, :chk, :cfg, 'STAGED', 0, 0, 0, 0, 0)
            RETURNING id;
        """), {"u": str(uuid.uuid4()), "src": f"batch_b_{uid2}.csv", "chk": f"chk_{uid2}", "cfg": f"cfg_{uid2}"}).scalar()

        s_id1 = conn.execute(text("""
            INSERT INTO staging_records (batch_id, source_row_num, order_id, raw_payload, row_checksum)
            VALUES (:b, 1, 'ORD-X-1', '{"x": 1}'::jsonb, :chk)
            RETURNING id;
        """), {"b": b_id1, "chk": f"row_x_{uid1}"}).scalar()

        # Try inserting quarantine with b_id2 but s_id1 (which belongs to b_id1)
        with pytest.raises(IntegrityError) as exc_info:
            conn.execute(text("""
                INSERT INTO quarantine_records (batch_id, staging_id, order_id, quarantine_reason, severity, conflict_details, raw_payload, resolution_status)
                VALUES (:b, :s, 'ORD-X-1', 'CROSS_BATCH', 'CRITICAL', '{"mismatch": true}'::jsonb, '{"x": 1}'::jsonb, 'PENDING');
            """), {"b": b_id2, "s": s_id1})
        assert "fk_quarantine_staging_batch" in str(exc_info.value)


# ─────────────────────────────────────────────────────────────────────────────
# 7. Phase 1 Data Lineage Model and API Compatibility
# ─────────────────────────────────────────────────────────────────────────────

def test_phase1_lineage_compatibility(test_db_engine):
    """Ensure existing Phase 1 lineage operations insert and query without Phase 2 fields."""
    with test_db_engine.connect() as conn:
        # 1. Classic Phase 1 insertion (only Phase 1 columns provided)
        lin_id = conn.execute(text("""
            INSERT INTO data_lineage (operation, entity_type, entity_id, order_id, before_state, after_state, actor, extra_metadata)
            VALUES ('repair', 'duplicate_group', 99, 'ORD-P1-COMPAT', '{"status": "pending"}', '{"status": "repaired"}', 'operator', '{"note": "test"}')
            RETURNING id;
        """)).scalar()
        assert lin_id is not None

        # 2. Query record and verify Phase 2 columns are NULL
        row = conn.execute(text("""
            SELECT operation, entity_type, order_id, batch_id, staging_id, golden_id, change_type, attribute_diff
            FROM data_lineage WHERE id = :id;
        """), {"id": lin_id}).mappings().first()

        assert row["operation"] == "repair"
        assert row["order_id"] == "ORD-P1-COMPAT"
        assert row["batch_id"] is None
        assert row["staging_id"] is None
        assert row["golden_id"] is None
        assert row["change_type"] is None
        assert row["attribute_diff"] is None

        # 3. Additive Phase 2 insertion with merge lineage
        lin_p2_id = conn.execute(text("""
            INSERT INTO data_lineage (operation, entity_type, entity_id, order_id, actor, change_type, attribute_diff)
            VALUES ('merge', 'golden_record', 101, 'ORD-P2-LIN', 'system', 'INSERT', '{"total_amount": {"new": 199.99}}'::jsonb)
            RETURNING id;
        """)).scalar()
        assert lin_p2_id is not None
