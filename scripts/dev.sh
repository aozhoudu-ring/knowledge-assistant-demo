#!/usr/bin/env bash
set -euo pipefail
uvicorn app.main:app --reload --reload-dir app --reload-dir static --port 8000
