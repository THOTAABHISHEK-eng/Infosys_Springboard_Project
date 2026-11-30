"""
Database Engine & Session Configuration for AI Attention Management System
Uses SQLite with SQLAlchemy for local-first persistence.
"""

from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker
import os

DB_DIR = os.path.dirname(os.path.abspath(__file__))
DATABASE_URL = f"sqlite:///{os.path.join(DB_DIR, 'attention_system.db')}"

engine = create_engine(
    DATABASE_URL,
    connect_args={"check_same_thread": False}
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def ensure_schema_migrations():
    """Self-healing migration adding any new columns to existing SQLite database."""
    import sqlite3
    db_file = os.path.join(DB_DIR, "attention_system.db")
    if not os.path.exists(db_file):
        return
    try:
        with sqlite3.connect(db_file) as conn:
            cur = conn.cursor()
            cur.execute("PRAGMA table_info(activity_records)")
            cols = [r[1] for r in cur.fetchall()]
            needed = [
                ("source", "TEXT DEFAULT 'browser'"),
                ("app_name", "TEXT"),
                ("window_title", "TEXT"),
                ("process_name", "TEXT"),
                ("idle_seconds", "INTEGER DEFAULT 0"),
                ("user_id", "INTEGER DEFAULT 1")
            ]
            for col_name, col_type in needed:
                if col_name not in cols:
                    cur.execute(f"ALTER TABLE activity_records ADD COLUMN {col_name} {col_type}")
            conn.commit()
    except Exception:
        pass

ensure_schema_migrations()

