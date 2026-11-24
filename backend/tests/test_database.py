"""Tests ensuring PostgreSQL exclusivity, connection, and tables."""
import pytest
from pydantic import ValidationError
from sqlalchemy import text
from app.core.config import Settings
from app.core.database import engine


def test_sqlite_is_strictly_rejected():
    """Verify that SQLite connection strings cannot be configured."""
    with pytest.raises(ValidationError) as exc_info:
        Settings(DATABASE_URL="sqlite:///./data/test.db")
    assert "PostgreSQL is required exclusively" in str(exc_info.value)


def test_sqlite_memory_is_rejected():
    """Verify that in-memory SQLite is also strictly rejected."""
    with pytest.raises(ValidationError) as exc_info:
        Settings(DATABASE_URL="sqlite:///:memory:")
    assert "PostgreSQL is required exclusively" in str(exc_info.value)


def test_postgresql_url_is_accepted():
    """Verify that PostgreSQL URLs are properly validated and accepted."""
    s = Settings(DATABASE_URL="postgresql+psycopg2://postgres:secret@localhost:5432/duplicate_safe_merge")
    assert s.DATABASE_URL.startswith("postgresql")


def test_live_postgresql_connection():
    """Verify live PostgreSQL connectivity: version() and current_database()."""
    with engine.connect() as conn:
        res = conn.execute(text("SELECT version(), current_database();")).fetchone()
        version, db_name = res
        assert "PostgreSQL" in version
        assert db_name == "duplicate_safe_merge"


def test_postgresql_tables_exist():
    """Verify that all required tables exist in duplicate_safe_merge."""
    expected_tables = {"alembic_version", "records", "duplicate_groups", "data_lineage", "upload_sessions"}
    with engine.connect() as conn:
        res = conn.execute(text("SELECT table_name FROM information_schema.tables WHERE table_schema='public';"))
        existing_tables = {r[0] for r in res.fetchall()}
        assert expected_tables.issubset(existing_tables)
