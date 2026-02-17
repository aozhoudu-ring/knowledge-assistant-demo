from __future__ import annotations
import os
import time
from .db import fetch_all
from .embeddings import hash_embed
from .vector_store import search as milvus_search

TOP_K_DEFAULT = 5

def _fetch_by_chunk_ids(chunk_ids: list[str]) -> list[dict]:
    if not chunk_ids:
        return []
    sql = """
    SELECT
      d.doc_id,
      c.chunk_id,
      d.source_file,
      d.category,
      c.locator_page AS page,
      c.content
    FROM chunks c
    JOIN docs d ON d.doc_id = c.doc_id
    WHERE c.chunk_id = ANY(%(ids)s)
    """
    rows = fetch_all(sql, {"ids": chunk_ids})
    # 方便按 chunk_id 查回
    by_id = {r["chunk_id"]: r for r in rows}
    return [by_id[cid] for cid in chunk_ids if cid in by_id]

# ---------- PG substring backend ----------
def _pg_search(query: str, category: str, top_k: int) -> list[dict]:
    pattern = f"%{query}%"
    sql = """
    SELECT
      d.doc_id,
      c.chunk_id,
      d.source_file,
      d.category,
      c.locator_page AS page,
      c.content,
      (
        (length(c.content) - length(replace(c.content, %(q)s, '')))
        / NULLIF(length(%(q)s), 0)
      )::float AS score
    FROM chunks c
    JOIN docs d ON d.doc_id = c.doc_id
    WHERE c.content ILIKE %(pattern)s
      AND (%(cat)s = 'all' OR d.category = %(cat)s)
    ORDER BY score DESC NULLS LAST, c.chunk_index ASC
    LIMIT %(top_k)s
    """
    return fetch_all(sql, {"q": query, "pattern": pattern, "cat": category, "top_k": top_k})

# ---------- Milvus backend ----------
def _milvus_search(query: str, category: str, top_k: int) -> list[dict]:
    qv = hash_embed(query)

    def do(expr: str, k: int) -> list[tuple[str, float]]:
        return milvus_search(qv, expr=expr, top_k=k)

    # expr 里字段名与 milvus schema 对齐
    if category == "all":
        first = do('category == "架构设计"', top_k)
        if len(first) >= top_k:
            ids_scores = first
        else:
            fb = do('chunk_id != ""', top_k * 2)
            seen = {cid for cid, _ in first}
            merged = list(first)
            for cid, sc in fb:
                if cid in seen:
                    continue
                merged.append((cid, sc))
                seen.add(cid)
                if len(merged) >= top_k:
                    break
            ids_scores = merged
    else:
        ids_scores = do(f'category == "{category}"', top_k)

    chunk_ids = [cid for cid, _ in ids_scores]
    rows = _fetch_by_chunk_ids(chunk_ids)
    score_map = {cid: sc for cid, sc in ids_scores}
    for r in rows:
        r["score"] = float(score_map.get(r["chunk_id"], 0.0))
    return rows

# ---------- Unified ----------
def rag_search(query: str, category: str, top_k: int = TOP_K_DEFAULT) -> tuple[list[dict], dict]:
    t0 = time.time()
    backend = os.getenv("DEMO_RETRIEVER_BACKEND", "pg").lower().strip()

    try:
        if backend == "milvus":
            hits = _milvus_search(query, category, top_k)
        else:
            # 原来的 PG 子串检索 + category=all 策略
            if category == "all":
                first = _pg_search(query, "架构设计", top_k)
                if len(first) >= top_k:
                    hits = first
                else:
                    fb = _pg_search(query, "all", top_k * 2)
                    seen = {(h["doc_id"], h["chunk_id"]) for h in first}
                    merged = list(first)
                    for h in fb:
                        k = (h["doc_id"], h["chunk_id"])
                        if k in seen:
                            continue
                        merged.append(h)
                        seen.add(k)
                        if len(merged) >= top_k:
                            break
                    hits = merged
            else:
                hits = _pg_search(query, category, top_k)
    except Exception as e:
        # fallback：Milvus 不可用时自动回 PG，保证 demo 不崩
        hits = _pg_search(query, category if category != "all" else "all", top_k)
        backend = "pg(fallback)"
        err = str(e)
    else:
        err = None

    meta = {
        "latency_ms": int((time.time() - t0) * 1000),
        "result_count": len(hits),
        "category_used": category,
        "top_k": top_k,
        "backend": backend,
    }
    if err:
        meta["fallback_error"] = err[:200]
    return hits, meta
