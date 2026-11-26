import os
import sys
from logging.config import fileConfig

from alembic import context
from sqlalchemy import create_engine

# Add backend directory to sys.path so app imports succeed
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from app.core.config import get_settings
from app.core.database import engine as default_engine, Base
# Import all models to ensure complete metadata registration
from app.models import (  # noqa: F401
    Record, DuplicateGroup, DataLineage, UploadSession,
    MergeBatch, StagingRecord, GoldenRecord, QuarantineRecord
)

config = context.config

if config.config_file_name is not None:
    fileConfig(config.config_file_name)

settings = get_settings()

target_metadata = Base.metadata


def get_target_engine():
    """Support dynamic URL override for safe disposable test migrations."""
    override_url = (
        context.get_x_argument(as_dictionary=True).get("db_url") or
        os.environ.get("ALEMBIC_DATABASE_URL")
    )
    if override_url:
        return create_engine(override_url)
    return default_engine


def run_migrations_offline() -> None:
    """Run migrations in 'offline' mode."""
    target_url = (
        context.get_x_argument(as_dictionary=True).get("db_url") or
        os.environ.get("ALEMBIC_DATABASE_URL") or
        settings.DATABASE_URL
    )
    context.configure(
        url=target_url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )

    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    """Run migrations in 'online' mode."""
    target_engine = get_target_engine()
    with target_engine.connect() as connection:
        context.configure(
            connection=connection,
            target_metadata=target_metadata,
        )

        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
