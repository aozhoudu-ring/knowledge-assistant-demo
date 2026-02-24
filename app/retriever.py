from __future__ import annotations
import os
import re
import time
from .db import fetch_all
from .embeddings import embed
from .vector_store import search as milvus_search

TOP_K_DEFAULT = 5

_STOP = {"什么","为什么","如何","怎么","是否","可以","一下","这个","那个","我们","你们","公司","制度","问题","需要","进行","关于"}

def _extract_tokens(q: str) -> list[str]:
    # 提取中英文/数字连续串，长度>=2，按长度优先
    parts = re.findall(r"[A-Za-z0-9\u4e00-\u9fff]{2,}", q)
    parts = [p for p in parts if p not in _STOP]
    parts.sort(key=len, reverse=True)
    return parts[:8]

def _lexical_match(query: str, content: str) -> bool:
    toks = _extract_tokens(query)
    return any(t in content for t in toks)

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
    by_id = {r["chunk_id"]: r for r in rows}
    return [by_id[cid] for cid in chunk_ids if cid in by_id]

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

def _milvus_candidates(query: str, category: str, top_k: int) -> tuple[list[dict], list[float]]:
    qv = embed(query)

    def do(expr: str, k: int):
        return milvus_search(qv, expr=expr, top_k=k)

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
    scores = [float(sc) for _, sc in ids_scores]

    rows = _fetch_by_chunk_ids(chunk_ids)
    score_map = {cid: float(sc) for cid, sc in ids_scores}
    for r in rows:
        r["score"] = score_map.get(r["chunk_id"], 0.0)
    return rows, scores

def rag_search(query: str, category: str, top_k: int = TOP_K_DEFAULT) -> tuple[list[dict], dict]:
    t0 = time.time()
    backend = os.getenv("DEMO_RETRIEVER_BACKEND", "pg").lower().strip()
    embedder = os.getenv("DEMO_EMBEDDER", "hash").lower().strip()

    # bge 可用时阈值可以高些；hash 默认阈值必须很低（否则永远过不了）
    default_th = "0.35" if embedder == "bge" else "0.00"
    threshold = float(os.getenv("DEMO_SCORE_THRESHOLD", default_th))

    try:
        if backend == "milvus":
            cand_rows, cand_scores = _milvus_candidates(query, category, top_k)
            raw_best = max(cand_scores) if cand_scores else None

            # 证据门控：词面命中 OR 分数达标
            kept = []
            for r in cand_rows:
                if _lexical_match(query, r["content"]) or float(r.get("score") or 0.0) >= threshold:
                    kept.append(r)

            hits = kept[:top_k]
            best = max([float(r.get("score") or 0.0) for r in hits], default=None)
        else:
            hits = _pg_search(query, category if category != "all" else "all", top_k)
            raw_best = max([float(h.get("score") or 0.0) for h in hits], default=None)
            best = raw_best
    except Exception as e:
        # fallback：保证 demo 不崩
        hits = _pg_search(query, category if category != "all" else "all", top_k)
        backend = "pg(fallback)"
        raw_best = max([float(h.get("score") or 0.0) for h in hits], default=None)
        best = raw_best
        err = str(e)
    else:
        err = None

    meta = {
        "latency_ms": int((time.time() - t0) * 1000),
        "result_count": len(hits),
        "category_used": category,
        "top_k": top_k,
        "backend": backend,
        "embedder": embedder,
        "score_threshold": threshold,
        "raw_best_score": raw_best,   # 未门控前 top1 分
        "best_score": best,           # 门控后 top1 分
        "gate": "lexical_or_score",
    }
    if err:
        meta["fallback_error"] = err[:200]
    return hits, meta
