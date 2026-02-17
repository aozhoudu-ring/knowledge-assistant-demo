#!/usr/bin/env bash
set -euo pipefail
docker exec -i demo-postgres psql -U demo -d demo_ka < db/schema.sql
echo "db schema applied."
