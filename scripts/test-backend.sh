#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")/.."
set -a
source .env
set +a

docker compose up -d db
test_db_exists=$(docker compose exec -T db psql -U "$POSTGRES_USER" -d postgres -tAc "SELECT 1 FROM pg_database WHERE datname = 'liberrex_test'")
if [[ "$test_db_exists" != "1" ]]; then
  docker compose exec -T db psql -U "$POSTGRES_USER" -d postgres -c "CREATE DATABASE liberrex_test"
fi

docker compose build backend
test_url="postgresql+psycopg://${POSTGRES_USER}:${POSTGRES_PASSWORD}@db:5432/liberrex_test"
docker compose run --rm -T -e DATABASE_URL="$test_url" backend pytest -q
