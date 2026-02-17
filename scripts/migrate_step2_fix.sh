#!/usr/bin/env bash
set -euo pipefail
docker exec -i demo-postgres psql -U demo -d demo_ka < db/schema_step2_fix.sql
echo "db step2 fix applied."
