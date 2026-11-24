"""Verification script to test PostgreSQL connectivity and run Alembic migrations."""
import sys
from sqlalchemy import text
from app.core.config import get_settings
from app.core.database import engine

def main():
    settings = get_settings()
    print("Testing PostgreSQL connection using settings.DATABASE_URL:")
    # Mask password for display
    safe_url = settings.DATABASE_URL
    if "@" in safe_url and ":" in safe_url.split("@")[0]:
        prefix, rest = safe_url.split("@", 1)
        scheme_user, _ = prefix.rsplit(":", 1)
        safe_url = f"{scheme_user}:****@{rest}"
    print(f"Target URL: {safe_url}")

    try:
        with engine.connect() as conn:
            result = conn.execute(text("SELECT version(), current_database();")).fetchone()
            print("\n PostgreSQL Connection SUCCESSFUL!")
            print(f"PostgreSQL Version : {result[0]}")
            print(f"Connected Database : {result[1]}")
            return 0
    except Exception as exc:
        print("\n❌ PostgreSQL Connection FAILED:")
        print(str(exc))
        return 1

if __name__ == "__main__":
    sys.exit(main())
