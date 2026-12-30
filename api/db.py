from sqlalchemy import Column, MetaData, String, Table, Text, create_engine, delete, insert, select

from api import config

metadata = MetaData()

documents = Table(
    "documents",
    metadata,
    Column("id", String(32), primary_key=True),
    Column("source", String(16), nullable=False),
    Column("title", Text),
    Column("url", Text),
    Column("date", String(32)),
    Column("status", String(64)),
    Column("body", Text),
)

_engine = None


def get_engine():
    global _engine
    if _engine is None:
        _engine = create_engine(config.DATABASE_URL, pool_pre_ping=True)
        metadata.create_all(_engine)
    return _engine


def replace_documents(rows: list[dict]) -> None:
    """Full reload. The index build is the only writer, so no upsert logic."""
    with get_engine().begin() as conn:
        conn.execute(delete(documents))
        for i in range(0, len(rows), 1000):
            conn.execute(insert(documents), rows[i : i + 1000])


def get_document(doc_id: str) -> dict | None:
    with get_engine().connect() as conn:
        row = conn.execute(select(documents).where(documents.c.id == doc_id)).mappings().first()
    return dict(row) if row else None
