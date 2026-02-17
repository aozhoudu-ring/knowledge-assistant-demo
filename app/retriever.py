from __future__ import annotations
import time
from .db import fetch_all

TOP_K_DEFAULT = 5

def _search(query: str, category: str, top_k: int) -> list[dict]:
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

def rag_search(query: str, category: str, top_k: int = TOP_K_DEFAULT) -> tuple[list[dict], dict]:
    t0 = time.time()

    if category == "all":
        first = _search(query, "架构设计", top_k)
        if len(first) >= top_k:
            hits = first
        else:
            fallback = _search(query, "all", top_k * 2)
            seen = {(h["doc_id"], h["chunk_id"]) for h in first}
            merged = list(first)
            for h in fallback:
                k = (h["doc_id"], h["chunk_id"])
                if k in seen:
                    continue
                merged.append(h)
                seen.add(k)
                if len(merged) >= top_k:
                    break
            hits = merged
    else:
        hits = _search(query, category, top_k)

    meta = {
        "latency_ms": int((time.time() - t0) * 1000),
        "result_count": len(hits),
        "category_used": category,
        "top_k": top_k,
    }
    return hits, meta
