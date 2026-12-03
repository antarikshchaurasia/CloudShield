import logging
import threading
from contextlib import contextmanager
from sqlalchemy import create_engine, event, text
from sqlalchemy.engine import Engine
from sqlalchemy.orm import declarative_base, sessionmaker
from backend.app.core.config import settings

logger = logging.getLogger(__name__)


@event.listens_for(Engine, "connect")
def _enable_sqlite_foreign_keys(dbapi_connection, connection_record):
    """Ensure SQLite enforces ON DELETE CASCADE / SET NULL identically to PostgreSQL."""
    module_name = type(dbapi_connection).__module__
    if "sqlite3" in module_name:
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()


def build_engine(target_url: str) -> Engine:
    """Create SQLAlchemy engine tailored for PostgreSQL pooling or SQLite local thread safety."""
    if target_url.startswith("sqlite"):
        return create_engine(
            target_url,
            connect_args={"check_same_thread": False},
        )
    return create_engine(
        target_url,
        pool_size=settings.DB_POOL_SIZE,
        max_overflow=settings.DB_MAX_OVERFLOW,
        pool_pre_ping=settings.DB_POOL_PRE_PING,
    )


database_url = settings.DATABASE_URL
try:
    engine = build_engine(database_url)
    with engine.connect() as conn:
        pass
except Exception as e:
    logger.warning(f"Could not connect to configured DATABASE_URL ({database_url}): {e}. Falling back to SQLite.")
    database_url = settings.DB_SQLITE_FALLBACK_URL
    engine = build_engine(database_url)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


def get_db():
    db = SessionLocal()
    try:
        yield db
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


def init_db():
    from backend.app.models import models  # noqa: F401
    Base.metadata.create_all(bind=engine)


@contextmanager
def transactional(db):
    try:
        yield db
        db.commit()
    except Exception:
        db.rollback()
        raise


def check_database_health() -> dict:
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        return {
            "connected": True,
            "dialect": engine.dialect.name,
            "fallback_active": engine.dialect.name == "sqlite" and not settings.DATABASE_URL.startswith("sqlite"),
        }
    except Exception as exc:
        return {
            "connected": False,
            "dialect": engine.dialect.name,
            "error": str(exc),
        }
