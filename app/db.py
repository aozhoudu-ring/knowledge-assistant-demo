from __future__ import annotations
import json
from psycopg_pool import ConnectionPool
from psycopg.rows import dict_row
from .settings import settings

_pool: ConnectionPool | None = None

def get_pool() -> ConnectionPool:
    global _pool
    if _pool is None:
        _pool = ConnectionPool(conninfo=settings.db_dsn, min_size=1, max_size=5, timeout=5, open=True)
    return _pool

def fetch_one(sql: str, params: dict) -> dict | None:
    with get_pool().connection() as conn:
        with conn.cursor(row_factory=dict_row) as cur:
            cur.execute(sql, params)
            return cur.fetchone()

def fetch_all(sql: str, params: dict) -> list[dict]:
    with get_pool().connection() as conn:
        with conn.cursor(row_factory=dict_row) as cur:
            cur.execute(sql, params)
            return cur.fetchall()

def exec_one(sql: str, params: dict) -> dict:
    with get_pool().connection() as conn:
        with conn.cursor(row_factory=dict_row) as cur:
            cur.execute(sql, params)
            row = cur.fetchone()
            conn.commit()
            return row or {}

def exec(sql: str, params: dict) -> None:
    with get_pool().connection() as conn:
        with conn.cursor() as cur:
            cur.execute(sql, params)
            conn.commit()

def to_jsonb_str(obj) -> str:
    return json.dumps(obj, ensure_ascii=False)
