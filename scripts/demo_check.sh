#!/usr/bin/env bash
set -euo pipefail

echo "[1] healthz"
curl --noproxy '*' --max-time 2 -sS http://127.0.0.1:8000/healthz; echo

echo "[2] hit case (citations should be non-empty)"
curl --noproxy '*' --max-time 5 -sS -X POST http://127.0.0.1:8000/chat \
  -H 'Content-Type: application/json' \
  -d '{"query":"为什么必须先检索再回答","category":"all"}'
echo

echo "[3] miss case (uncertainty=true)"
curl --noproxy '*' --max-time 5 -sS -X POST http://127.0.0.1:8000/chat \
  -H 'Content-Type: application/json' \
  -d '{"query":"公司年假制度是什么？","category":"all"}'
echo

echo "[4] metrics"
curl --noproxy '*' --max-time 5 -sS "http://127.0.0.1:8000/metrics?metric_key=tool_usage_by_tool&days=7"; echo
