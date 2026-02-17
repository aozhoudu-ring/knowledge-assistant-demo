from __future__ import annotations
import os
import sys
from pathlib import Path
from typing import List

import psycopg
from psycopg.rows import dict_row
from pymilvus import Collection

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.vector_store import connect, COLLECTION_NAME
from app.embeddings import hash_embed

DB_DSN = os.getenv("DEMO_DB_DSN", "postgresql://demo:demo_pwd@127.0.0.1:5432/demo_ka")

def fetch_chunks() -> List[dict]:
    sql = """
    SELECT
      c.chunk_id,
      c.doc_id,
      d.category,
      d.source_file,
      COALESCE(c.locator_page, 0) AS page,
      c.content
    FROM chunks c
    JOIN docs d ON d.doc_id = c.doc_id
    ORDER BY d.category, c.doc_id, c.chunk_index
    """
    with psycopg.connect(DB_DSN, row_factory=dict_row) as conn:
        with conn.cursor() as cur:
            cur.execute(sql)
            return cur.fetchall()

if __name__ == "__main__":
    connect()
    col = Collection(COLLECTION_NAME)
    col.load()

    rows = fetch_chunks()
    if not rows:
        raise SystemExit("no chunks in postgres, run: python scripts/ingest_md.py")

    # demo 简化：清空旧数据
    col.delete(expr='chunk_id != ""')

    chunk_ids, doc_ids, categories, source_files, pages, vecs = [], [], [], [], [], []
    for r in rows:
        chunk_ids.append(r["chunk_id"])
        doc_ids.append(r["doc_id"])
        categories.append(r["category"])
        source_files.append(r["source_file"])
        pages.append(int(r["page"] or 0))
        vecs.append(hash_embed(r["content"]))

    col.insert([chunk_ids, doc_ids, categories, source_files, pages, vecs])
    col.flush()
    col.load()
    print(f"milvus ingested: {len(rows)} chunks")
