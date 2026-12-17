#!/usr/bin/env bash
# Reproducible Linux Staging Certification Script for TB-06
# Requires: PostgreSQL 18.6, PgBouncer, Python 3.11 (.venv-tryton)
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
cd "$REPO_ROOT"

echo "=== 1. Verify PostgreSQL 18.6 max_connections >= 100 (85-conn budget) ==="
psql -h 127.0.0.1 -p 5432 -U postgres -tAc "SHOW max_connections;"

echo "=== 2. Start PgBouncer with pool_mode = session ==="
# Ensure /etc/pgbouncer/userlist.txt contains SCRAM-SHA-256 verifier for postgres & app roles
pgbouncer -d "$REPO_ROOT/deploy/staging/pgbouncer.ini"
sleep 1
psql -h 127.0.0.1 -p 6432 -U postgres pgbouncer -c "SHOW CONFIG;" | grep -E "pool_mode|max_client_conn|default_pool_size|max_db_connections"

echo "=== 3. Run multi-tenant isolation & advisory lock suite through PgBouncer ==="
export TZ="UTC"
export ERASYNTECH_TEST_PG_DSN="host=127.0.0.1 port=6432 dbname=postgres user=postgres"
.venv-tryton/bin/python -m pytest bff/tests/test_phase6_multitenant_platform.py -v

echo "=== 4. Run 4-worker BFF + Tryton benchmark (1..200 concurrent users) through PgBouncer ==="
.venv-tryton/bin/python scripts/tb06_multiworker_benchmark.py

echo "=== 5. Capture PgBouncer pool & stats ==="
psql -h 127.0.0.1 -p 6432 -U postgres pgbouncer -c "SHOW POOLS; SHOW STATS;"
