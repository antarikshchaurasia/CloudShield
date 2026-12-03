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


def initialize_engine_with_fallback(primary_url: str, fallback_url: str = settings.DB_SQLITE_FALLBACK_URL) -> tuple[Engine, str, bool]:
    """Attempt connection to primary_url (e.g. PostgreSQL) and fall back to SQLite seamlessly."""
    try:
        candidate = build_engine(primary_url)
        with candidate.connect() as conn:
            conn.execute(text("SELECT 1"))
        return candidate, primary_url, False
    except Exception as exc:
        logger.warning(f"Primary DB unavailable ({primary_url}): {exc}. Using SQLite fallback ({fallback_url}).")
        fb_engine = build_engine(fallback_url)
        return fb_engine, fallback_url, True


engine, database_url, FALLBACK_ACTIVE = initialize_engine_with_fallback(
    settings.DATABASE_URL, settings.DB_SQLITE_FALLBACK_URL
)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

_SESSION_LOCK = threading.Lock()
_ACTIVE_SESSIONS = 0


def get_active_session_count() -> int:
    with _SESSION_LOCK:
        return _ACTIVE_SESSIONS


def get_db():
    global _ACTIVE_SESSIONS
    db = SessionLocal()
    with _SESSION_LOCK:
        _ACTIVE_SESSIONS += 1
    try:
        yield db
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()
        with _SESSION_LOCK:
            _ACTIVE_SESSIONS = max(0, _ACTIVE_SESSIONS - 1)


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
            "fallback_active": FALLBACK_ACTIVE,
            "active_sessions": get_active_session_count(),
        }
    except Exception as exc:
        return {
            "connected": False,
            "dialect": engine.dialect.name,
            "error": str(exc),
        }


@contextmanager
def managed_session():
    """Standalone session context manager mirroring FastAPI get_db() lifecycle."""
    gen = get_db()
    db = next(gen)
    try:
        yield db
    except Exception as exc:
        try:
            gen.throw(exc)
        except Exception:
            pass
        raise
    finally:
        try:
            next(gen, None)
        except StopIteration:
            pass
