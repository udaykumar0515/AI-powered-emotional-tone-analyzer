"""
database.py – SQLAlchemy engine, automatic SQLite fallback, and session factory.

Reads connection credentials from environment variables via python-dotenv.
Uses DATABASE_URL when explicitly set; otherwise attempts MySQL and falls back
gracefully to local SQLite (`moodmentor.db`) if MySQL is unavailable on a fresh device.
"""

import os
from dotenv import load_dotenv
from sqlalchemy import create_engine, inspect, text
from sqlalchemy.orm import sessionmaker, DeclarativeBase

load_dotenv()

DEFAULT_SQLITE_URL = "sqlite:///./moodmentor.db"


def _resolve_database_url() -> tuple[str, str]:
    """Return (database_url, backend_name) with safe SQLite fallback."""
    explicit_url = os.getenv("DATABASE_URL", "").strip()
    if explicit_url:
        backend_name = "sqlite" if explicit_url.startswith("sqlite") else "mysql"
        return explicit_url, backend_name

    db_backend = os.getenv("DB_BACKEND", "").strip().lower()
    if db_backend == "sqlite":
        return DEFAULT_SQLITE_URL, "sqlite"

    db_host = os.getenv("DB_HOST", "localhost")
    db_port = os.getenv("DB_PORT", "3306")
    db_name = os.getenv("DB_NAME", "moodmentor")
    db_user = os.getenv("DB_USER", "root")
    db_password = os.getenv("DB_PASSWORD", "")

    mysql_url = (
        f"mysql+pymysql://{db_user}:{db_password}@{db_host}:{db_port}/{db_name}"
        "?charset=utf8mb4"
    )

    # Probe MySQL quickly; fall back to local SQLite if unreachable (e.g., fresh device)
    try:
        probe_engine = create_engine(
            mysql_url,
            connect_args={"connect_timeout": 2},
            pool_pre_ping=True,
        )
        with probe_engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        probe_engine.dispose()
        return mysql_url, "mysql"
    except Exception:
        return DEFAULT_SQLITE_URL, "sqlite"


DATABASE_URL, ACTIVE_DB_BACKEND = _resolve_database_url()

if ACTIVE_DB_BACKEND == "sqlite":
    engine = create_engine(
        DATABASE_URL,
        connect_args={"check_same_thread": False},
        echo=False,
    )
else:
    engine = create_engine(
        DATABASE_URL,
        pool_pre_ping=True,
        pool_recycle=1800,
        echo=False,
    )

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


class Base(DeclarativeBase):
    """Declarative base shared by all ORM models."""
    pass


def get_db():
    """FastAPI dependency yielding a database session and closing it afterwards."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db():
    """Create all tables defined in ORM models and migrate any newly added User columns."""
    from backend.models import db_models  # noqa: F401
    Base.metadata.create_all(bind=engine)

    # Lightweight idempotent column migration for existing SQLite / MySQL tables
    try:
        inspector = inspect(engine)
        if "users" in inspector.get_table_names():
            existing_cols = {c["name"] for c in inspector.get_columns("users")}
            migrations = [
                ("role", "VARCHAR(20) NOT NULL DEFAULT 'user'"),
                ("age", "INTEGER NULL"),
                ("gender", "VARCHAR(40) NULL"),
                ("occupation", "VARCHAR(120) NULL"),
                ("wellness_goal", "VARCHAR(120) NULL"),
            ]
            with engine.begin() as conn:
                for col_name, col_def in migrations:
                    if col_name not in existing_cols:
                        conn.execute(text(f"ALTER TABLE users ADD COLUMN {col_name} {col_def}"))

                # Promote configured ADMIN_EMAILS accounts to role='admin'
                admin_emails_raw = os.getenv("ADMIN_EMAILS", "")
                admin_emails = [e.strip().lower() for e in admin_emails_raw.split(",") if e.strip()]
                for adm_email in admin_emails:
                    conn.execute(
                        text("UPDATE users SET role = 'admin' WHERE LOWER(email) = :em"),
                        {"em": adm_email},
                    )
    except Exception:
        pass


def check_connection() -> bool:
    """Return True if the active database is reachable, False otherwise."""
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        return True
    except Exception:
        return False
