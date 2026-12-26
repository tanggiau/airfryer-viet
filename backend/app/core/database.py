from typing import Generator
from sqlalchemy import create_engine, event, inspect, text
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker
from app.core.config import settings


class Base(DeclarativeBase):
    pass


def _normalize_database_url(url: str) -> str:
    if url.startswith("postgres://"):
        return "postgresql+psycopg://" + url[len("postgres://") :]
    if url.startswith("postgresql://"):
        return "postgresql+psycopg://" + url[len("postgresql://") :]
    return url


DATABASE_URL = _normalize_database_url(settings.DATABASE_URL)
is_sqlite = DATABASE_URL.startswith("sqlite")
connect_args = {"check_same_thread": False} if is_sqlite else {}

engine_kwargs = {
    "connect_args": connect_args,
    "pool_pre_ping": True,
}
if not is_sqlite:
    engine_kwargs["pool_size"] = 5
    engine_kwargs["max_overflow"] = 10

engine = create_engine(DATABASE_URL, **engine_kwargs)

if is_sqlite:
    @event.listens_for(engine, "connect")
    def _set_sqlite_pragma(dbapi_connection, _connection_record):
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON;")
        cursor.execute("PRAGMA journal_mode=WAL;")
        cursor.close()

SessionLocal = sessionmaker(bind=engine, autocommit=False, autoflush=False, expire_on_commit=False)


def get_db() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def ensure_multisource_columns() -> None:
    """Idempotently adds Multi-Source Sync Engine columns to existing databases (SQLite & PostgreSQL)."""
    insp = inspect(engine)
    if "products" not in insp.get_table_names():
        return
    existing_cols = {c["name"] for c in insp.get_columns("products")}
    alter_stmts = []
    if "external_product_id" not in existing_cols:
        alter_stmts.append("ALTER TABLE products ADD COLUMN external_product_id VARCHAR(160)")
    if "data_source" not in existing_cols:
        alter_stmts.append("ALTER TABLE products ADD COLUMN data_source VARCHAR(40) DEFAULT 'manual'")
    if "source_url" not in existing_cols:
        alter_stmts.append("ALTER TABLE products ADD COLUMN source_url VARCHAR(1000) DEFAULT ''")
    if "availability_status" not in existing_cols:
        alter_stmts.append("ALTER TABLE products ADD COLUMN availability_status VARCHAR(40) DEFAULT 'in_stock'")
    if "data_verified_at" not in existing_cols:
        alter_stmts.append("ALTER TABLE products ADD COLUMN data_verified_at TIMESTAMP")
    if "field_provenance_json" not in existing_cols:
        json_type = "JSONB" if not is_sqlite else "JSON"
        alter_stmts.append(f"ALTER TABLE products ADD COLUMN field_provenance_json {json_type} DEFAULT '{{}}'")
    if "model_code" not in existing_cols:
        alter_stmts.append("ALTER TABLE products ADD COLUMN model_code VARCHAR(120) DEFAULT ''")
    if "color" not in existing_cols:
        alter_stmts.append("ALTER TABLE products ADD COLUMN color VARCHAR(100) DEFAULT ''")
    if "usage_guide" not in existing_cols:
        alter_stmts.append("ALTER TABLE products ADD COLUMN usage_guide TEXT DEFAULT ''")
    if "faq_json" not in existing_cols:
        json_type = "JSONB" if not is_sqlite else "JSON"
        alter_stmts.append(f"ALTER TABLE products ADD COLUMN faq_json {json_type} DEFAULT '[]'")

    if "product_images" in insp.get_table_names():
        img_cols = {c["name"] for c in insp.get_columns("product_images")}
        if "source" not in img_cols:
            alter_stmts.append("ALTER TABLE product_images ADD COLUMN source VARCHAR(50) DEFAULT 'admin_upload'")
        if "license_verified" not in img_cols:
            bool_def = "FALSE" if not is_sqlite else "0"
            alter_stmts.append(f"ALTER TABLE product_images ADD COLUMN license_verified BOOLEAN DEFAULT {bool_def}")
        if "updated_at" not in img_cols:
            alter_stmts.append("ALTER TABLE product_images ADD COLUMN updated_at TIMESTAMP")

    if alter_stmts:
        with engine.begin() as conn:
            for stmt in alter_stmts:
                conn.execute(text(stmt))
    # Ensure any newly added tables (e.g. product_variants) are created
    Base.metadata.create_all(bind=engine)
