"""Database engine, session factory, and base model configured exclusively for PostgreSQL."""
from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker
from .config import get_settings

settings = get_settings()

if not settings.DATABASE_URL.startswith(("postgresql://", "postgresql+psycopg2://")):
    raise RuntimeError(
        "Invalid database configuration: Only PostgreSQL is supported. SQLite has been removed."
    )

engine = create_engine(
    settings.DATABASE_URL,
    pool_size=10,
    max_overflow=20,
    pool_pre_ping=True,
    echo=settings.DEBUG,
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


def get_db():
    """FastAPI dependency – yields a PostgreSQL DB session and always closes it."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
