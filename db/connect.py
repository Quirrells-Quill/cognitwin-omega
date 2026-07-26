import os
import re
from pathlib import Path
from dotenv import load_dotenv
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker, declarative_base
from typing import Generator

# Load .env file from project root or db folder
env_path = Path(__file__).resolve().parent.parent / ".env"
load_dotenv(dotenv_path=env_path)

# Retrieve DATABASE_URL with fallback to local SQLite for development
DATABASE_URL = os.getenv(
    "DATABASE_URL", 
    "sqlite:///./cognitwin_omega.db"
)

# Set up connection pool settings for PostgreSQL vs SQLite
is_postgres = DATABASE_URL.startswith("postgresql")

engine_kwargs = {}
if is_postgres:
    engine_kwargs = {
        "pool_size": int(os.getenv("DB_POOL_SIZE", 10)),
        "max_overflow": int(os.getenv("DB_MAX_OVERFLOW", 20)),
        "pool_recycle": int(os.getenv("DB_POOL_RECYCLE", 1800)),
        "pool_pre_ping": True,
    }
elif DATABASE_URL.startswith("sqlite"):
    engine_kwargs = {
        "connect_args": {"check_same_thread": False}
    }

engine = create_engine(DATABASE_URL, **engine_kwargs)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


def get_db() -> Generator:
    """FastAPI database session dependency generator."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db_schema(schema_file_path: str = None) -> None:
    """Executes schema.sql DDL script and applies missing column migrations."""
    if schema_file_path is None:
        schema_file_path = os.path.join(os.path.dirname(__file__), "schema.sql")
    
    if os.path.exists(schema_file_path):
        with open(schema_file_path, "r", encoding="utf-8") as f:
            sql_script = f.read()
        
        is_sqlite = engine.dialect.name == "sqlite"
        
        with engine.connect() as conn:
            if is_sqlite:
                # Strip PL/pgSQL DO $$ ... $$ blocks for SQLite fallback
                sql_clean = re.sub(r"DO \$\$.*?\$\$;", "", sql_script, flags=re.DOTALL)
                sql_clean = sql_clean.replace("TIMESTAMPTZ", "DATETIME")
                sql_clean = sql_clean.replace("BIGSERIAL PRIMARY KEY", "INTEGER PRIMARY KEY AUTOINCREMENT")
                sql_clean = sql_clean.replace("SERIAL PRIMARY KEY", "INTEGER PRIMARY KEY AUTOINCREMENT")
                sql_clean = sql_clean.replace("BIGSERIAL", "INTEGER PRIMARY KEY AUTOINCREMENT")
                sql_clean = sql_clean.replace("SERIAL", "INTEGER PRIMARY KEY AUTOINCREMENT")
                sql_clean = sql_clean.replace("JSONB", "TEXT")
                sql_clean = sql_clean.replace("DOUBLE PRECISION", "REAL")
                # Remove composite PRIMARY KEY clause for SQLite autoincrement compatibility
                sql_clean = re.sub(r",\s*PRIMARY KEY\s*\([^\)]+\)", "", sql_clean, flags=re.IGNORECASE)
                
                statements = [stmt.strip() for stmt in sql_clean.split(";") if stmt.strip()]
                for stmt in statements:
                    try:
                        conn.execute(text(stmt))
                    except Exception:
                        pass
                conn.commit()
            else:
                try:
                    conn.execute(text(sql_script))
                    conn.commit()
                except Exception:
                    pass

            # Safe column migration check for alerts table
            migration_sqls = [
                "ALTER TABLE alerts ADD COLUMN overridden BOOLEAN DEFAULT 0;",
                "ALTER TABLE alerts ADD COLUMN override_note VARCHAR(512);",
            ]
            for mig_sql in migration_sqls:
                try:
                    conn.execute(text(mig_sql))
                    conn.commit()
                except Exception:
                    pass

            print(f"[DB] Initialized schema from {schema_file_path}")
    else:
        print(f"[DB Warning] Schema file not found at {schema_file_path}")
