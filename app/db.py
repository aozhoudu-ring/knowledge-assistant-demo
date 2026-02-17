from __future__ import annotations
from psycopg_pool import ConnectionPool
from psycopg.rows import dict_row
from .settings import settings

_pool: ConnectionPool | None = None

def get_pool() -> ConnectionPool:
    global _pool
    if _pool is None:
        _pool = ConnectionPool(conninfo=settings.db_dsn, min_size=1, max_size=5, timeout=5)
    return _pool

def fetch_all(sql: str, params: dict) -> list[dict]:
    with get_pool().connection() as conn:
        with conn.cursor(row_factory=dict_row) as cur:
            cur.execute(sql, params)
            return cur.fetchall()

def fetch_one(sql: str, params: dict) -> dict | None:
    with get_pool().connection() as conn:
        with conn.cursor(row_factory=dict_row) as cur:
            cur.execute(sql, params)
            return cur.fetchone()
