#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."

mkdir -p /mnt/d/wsl_cache/hf /mnt/d/wsl_cache/torch || true

echo "[1/6] build & up"
docker compose up -d --build

echo "[2/6] apply db schema"
./scripts/init_db.sh
./scripts/migrate_step2.sh
./scripts/migrate_step2_fix.sh

echo "[3/6] ingest docs into postgres (inside api container)"
docker compose exec -T api python scripts/ingest_md.py

echo "[4/6] (re)build milvus collection + ingest vectors (inside api container)"
docker compose exec -T api python scripts/milvus_init.py
docker compose exec -T api python scripts/milvus_ingest.py

echo "[5/6] smoke test"
curl --noproxy '*' --max-time 3 -sS http://127.0.0.1:8000/healthz && echo
curl --noproxy '*' --max-time 5 -sS -X POST http://127.0.0.1:8000/chat \
  -H 'Content-Type: application/json' \
  -d '{"query":"为什么必须先检索再回答？","category":"all"}' | head -c 300
echo
echo "[6/6] done -> open http://localhost:8000/"
