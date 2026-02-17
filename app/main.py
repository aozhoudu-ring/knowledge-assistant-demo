from __future__ import annotations
import time
from datetime import datetime, timezone
from typing import Any

from fastapi import FastAPI, HTTPException, Query
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from .db import fetch_all, fetch_one, exec, exec_one, to_jsonb_str
from .metrics_sql import METRICS
from .retriever import rag_search

app = FastAPI(title="Enterprise R&D Knowledge Assistant Demo", version="0.2.0")

# -------------------------
# Schemas
# -------------------------
class Citation(BaseModel):
    doc_id: str
    chunk_id: str
    source_file: str
    page: int | None = None
    quote: str

class ToolTrace(BaseModel):
    tool: str
    status: str
    latency_ms: int | None = None
    meta: dict[str, Any] = Field(default_factory=dict)

class ChatResponse(BaseModel):
    session_id: str
    message_id: str
    answer: str
    citations: list[Citation] = Field(default_factory=list)
    tool_trace: list[ToolTrace] = Field(default_factory=list)
    uncertainty: bool = False
    missing_info: list[str] = Field(default_factory=list)
    next_actions: list[str] = Field(default_factory=list)

class ChatRequest(BaseModel):
    session_id: str | None = None
    query: str
    category: str = "all"

# -------------------------
# Health
# -------------------------
@app.get("/healthz")
def healthz():
    return {"ok": True, "ts": datetime.now(timezone.utc).isoformat()}

@app.get("/db/healthz")
def db_healthz():
    row = fetch_one("SELECT 1 AS ok", {})
    return {"ok": bool(row and row.get("ok") == 1)}

# -------------------------
# Metrics (white-list)
# -------------------------
@app.get("/metrics")
def metrics(
    metric_key: str = Query(..., description="white-listed metric key"),
    days: int = Query(7, ge=1, le=90),
):
    if metric_key not in METRICS:
        raise HTTPException(status_code=400, detail=f"unknown metric_key: {metric_key}")
    rows = fetch_all(METRICS[metric_key], {"days": days})
    return {"metric_key": metric_key, "params": {"days": days}, "data": rows}

# -------------------------
# Citation open (demo)
# -------------------------
@app.get("/citations/open")
def open_citation(doc_id: str, chunk_id: str):
    row = fetch_one(
        """
        SELECT d.doc_id, d.source_file, d.category, c.chunk_id, c.locator_page AS page, c.content
        FROM chunks c JOIN docs d ON d.doc_id=c.doc_id
        WHERE d.doc_id=%(doc_id)s AND c.chunk_id=%(chunk_id)s
        """,
        {"doc_id": doc_id, "chunk_id": chunk_id},
    )
    if not row:
        raise HTTPException(status_code=404, detail="not found")
    return row

# -------------------------
# Chat (Agent-ish demo): always retrieve, log tool trace + citations, store metrics fields
# -------------------------
@app.post("/chat")
def chat(req: ChatRequest):
    t0 = time.time()
    q = (req.query or "").strip()
    if not q:
        raise HTTPException(status_code=400, detail="empty query")

    # 1) session
    if req.session_id:
        session_id = req.session_id
    else:
        session_id = exec_one("INSERT INTO sessions DEFAULT VALUES RETURNING session_id", {}).get("session_id")
        session_id = str(session_id)

    # 2) message row (insert first)
    msg = exec_one(
        """
        INSERT INTO messages(session_id, user_query, category)
        VALUES (%(session_id)s, %(q)s, %(cat)s)
        RETURNING message_id
        """,
        {"session_id": session_id, "q": q, "cat": req.category},
    )
    message_id = str(msg.get("message_id"))

    tool_trace: list[ToolTrace] = []
    citations: list[Citation] = []

    # 3) rag_search (必检索：demo 直接对所有问题都检索)
    hits, meta = rag_search(q, req.category, top_k=5)

    tool_call = exec_one(
        """
        INSERT INTO tool_calls(message_id, session_id, tool_name, status, latency_ms, category, result_count, params_json)
        VALUES (%(message_id)s, %(session_id)s, 'rag_search', 'ok', %(latency_ms)s, %(cat)s, %(result_count)s, %(params)s::jsonb)
        RETURNING tool_call_id
        """,
        {
            "message_id": message_id,
            "session_id": session_id,
            "latency_ms": meta["latency_ms"],
            "cat": meta["category_used"],
            "result_count": meta["result_count"],
            "params": to_jsonb_str({"query": q, "category": req.category, "top_k": 5}),
        },
    )
    tool_call_id = str(tool_call.get("tool_call_id"))

    tool_trace.append(ToolTrace(tool="rag_search", status="ok", latency_ms=meta["latency_ms"], meta=meta))

    # 4) retrieval_hits 记录
    for i, h in enumerate(hits, start=1):
        exec(
            """
            INSERT INTO retrieval_hits(tool_call_id, message_id, session_id, category, query, rank, doc_id, chunk_id, source_file, page, score)
            VALUES (%(tool_call_id)s, %(message_id)s, %(session_id)s, %(category)s, %(query)s, %(rank)s, %(doc_id)s, %(chunk_id)s, %(source_file)s, %(page)s, %(score)s)
            """,
            {
                "tool_call_id": tool_call_id,
                "message_id": message_id,
                "session_id": session_id,
                "category": h["category"],
                "query": q,
                "rank": i,
                "doc_id": h["doc_id"],
                "chunk_id": h["chunk_id"],
                "source_file": h["source_file"],
                "page": h["page"],
                "score": h.get("score"),
            },
        )

        quote = (h["content"][:160] + "…") if len(h["content"]) > 160 else h["content"]
        citations.append(
            Citation(
                doc_id=h["doc_id"],
                chunk_id=h["chunk_id"],
                source_file=h["source_file"],
                page=h["page"],
                quote=quote,
            )
        )

    # 5) answer（demo：用检索证据拼一个可讲的回答；没命中就不确定）
    if hits:
        answer = "根据知识库检索到的内容：\n- " + "\n- ".join([c.quote for c in citations[:2]])
        uncertainty = False
        missing_info: list[str] = []
        next_actions: list[str] = []
    else:
        answer = "未在当前知识库中检索到相关证据，无法确定。"
        uncertainty = True
        missing_info = ["需要提供更具体的关键词/文档位置/问题背景"]
        next_actions = ["尝试换关键词重问", "确认文档是否已入库", "指定 category 再检索"]

    resp = ChatResponse(
        session_id=session_id,
        message_id=message_id,
        answer=answer,
        citations=citations,
        tool_trace=tool_trace,
        uncertainty=uncertainty,
        missing_info=missing_info,
        next_actions=next_actions,
    )

    # 6) update messages metrics fields
    latency_ms = int((time.time() - t0) * 1000)
    json_valid = True
    citations_count = len(citations)
    strict_citations_count = len([c for c in citations if c.page is not None])

    exec(
        """
        UPDATE messages
        SET response_json=%(resp)s::jsonb,
            json_valid=%(json_valid)s,
            citations_count=%(citations_count)s,
            strict_citations_count=%(strict_citations_count)s,
            uncertainty=%(uncertainty)s,
            retrieval_rounds=%(retrieval_rounds)s,
            retrieval_total_hits=%(retrieval_total_hits)s,
            latency_ms=%(latency_ms)s
        WHERE message_id=%(message_id)s
        """,
        {
            "resp": to_jsonb_str(resp.model_dump()),
            "json_valid": json_valid,
            "citations_count": citations_count,
            "strict_citations_count": strict_citations_count,
            "uncertainty": uncertainty,
            "retrieval_rounds": 1,
            "retrieval_total_hits": len(hits),
            "latency_ms": latency_ms,
            "message_id": message_id,
        },
    )

    return resp.model_dump()

# -------------------------
# Static
# -------------------------
app.mount("/", StaticFiles(directory="static", html=True), name="static")
