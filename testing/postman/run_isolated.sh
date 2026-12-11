#!/bin/bash
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
cd "$ROOT"
REPORTS="$ROOT/testing/reports"
PYTHON="${PYTHON:-$ROOT/.venv/bin/python}"
if [ ! -x "$PYTHON" ]; then
  PYTHON="$(command -v python3 || command -v python || true)"
fi
if [ -z "$PYTHON" ]; then
  echo "Python was not found; install Python 3.12 or set PYTHON to its executable." >&2
  exit 1
fi
TMP_DIR="$(mktemp -d "${TMPDIR:-/tmp}/loanflow-phase3.XXXXXX")"
API_PID=""

cleanup() {
  if [ -n "$API_PID" ] && kill -0 "$API_PID" 2>/dev/null; then
    kill "$API_PID"
    wait "$API_PID" 2>/dev/null || true
  fi
  rm -rf "$TMP_DIR"
}
trap cleanup EXIT INT TERM

SOURCE_DB="$ROOT/loanflow_demo.db"
TEST_DB="$TMP_DIR/loanflow_phase3.sqlite"
COLLECTION="$ROOT/testing/postman/LoanFlow_Phase3.postman_collection.json"
ENVIRONMENT="$ROOT/testing/postman/LoanFlow_QA.postman_environment.json"
NEWMAN_JSON="$TMP_DIR/newman_run.json"
EXPORTED_ENV="$TMP_DIR/postman_environment.json"
API_LOG="$TMP_DIR/isolated_api.log"

DB_MODE="${LOANFLOW_TEST_DB_MODE:-snapshot}"
if [ "$DB_MODE" = "fresh" ]; then
  "$PYTHON" - "$TEST_DB" <<'PY'
import sqlite3
import sys

db = sqlite3.connect(sys.argv[1])
try:
    result = db.execute("PRAGMA integrity_check").fetchone()[0]
finally:
    db.close()
if result != "ok":
    raise SystemExit(f"Fresh isolated database failed integrity check: {result}")
print("Created fresh isolated Newman database; no project database was read.")
PY
elif [ "$DB_MODE" = "snapshot" ]; then
  if [ ! -f "$SOURCE_DB" ]; then
    echo "QA database not found: $SOURCE_DB (or set LOANFLOW_TEST_DB_MODE=fresh)" >&2
    exit 1
  fi
  "$PYTHON" - "$SOURCE_DB" "$TEST_DB" <<'PY'
import sqlite3
import sys

source, target = sys.argv[1:]
src = sqlite3.connect(f"file:{source}?mode=ro", uri=True)
dst = sqlite3.connect(target)
try:
    src.backup(dst)
finally:
    dst.close()
    src.close()
check = sqlite3.connect(f"file:{target}?mode=ro", uri=True)
try:
    result = check.execute("PRAGMA integrity_check").fetchone()[0]
finally:
    check.close()
if result != "ok":
    raise SystemExit(f"Isolated database snapshot failed integrity check: {result}")
print("Created isolated QA database snapshot; source database was opened read-only.")
PY
else
  echo "Unsupported LOANFLOW_TEST_DB_MODE: $DB_MODE (use snapshot or fresh)" >&2
  exit 1
fi

PORT="$("$PYTHON" - <<'PY'
import socket
s = socket.socket()
s.bind(("127.0.0.1", 0))
print(s.getsockname()[1])
s.close()
PY
)"
APP_ENV=ci \
DATABASE_URL="sqlite:///$TEST_DB" \
PYTHONPATH="$ROOT" \
"$PYTHON" -m uvicorn app.main:app --host 127.0.0.1 --port "$PORT" >"$API_LOG" 2>&1 &
API_PID=$!

READY=0
for _ in $(seq 1 40); do
  if curl -fsS "http://127.0.0.1:$PORT/health" >/dev/null 2>&1; then
    READY=1
    break
  fi
  if ! kill -0 "$API_PID" 2>/dev/null; then
    cat "$API_LOG" >&2
    echo "Isolated API server exited before becoming ready." >&2
    exit 1
  fi
  sleep 0.5
done
if [ "$READY" -ne 1 ]; then
  cat "$API_LOG" >&2
  echo "Isolated API server did not become ready." >&2
  exit 1
fi

mkdir -p "$REPORTS"
set +e
if [ -x "$ROOT/testing/postman/node_modules/.bin/newman" ]; then
  NEWMAN="$ROOT/testing/postman/node_modules/.bin/newman"
  "$NEWMAN" run "$COLLECTION" \
    --environment "$ENVIRONMENT" \
    --env-var "baseUrl=http://127.0.0.1:$PORT" \
    --reporters cli,json \
    --reporter-json-export "$NEWMAN_JSON" \
    --export-environment "$EXPORTED_ENV"
else
  npx --yes newman run "$COLLECTION" \
  --environment "$ENVIRONMENT" \
  --env-var "baseUrl=http://127.0.0.1:$PORT" \
  --reporters cli,json \
  --reporter-json-export "$NEWMAN_JSON" \
  --export-environment "$EXPORTED_ENV"
fi
NEWMAN_STATUS=$?
set -e

kill "$API_PID"
wait "$API_PID" 2>/dev/null || true
API_PID=""

"$PYTHON" "$ROOT/testing/reports/generate_reports.py" \
  --newman-json "$NEWMAN_JSON" \
  --environment "$EXPORTED_ENV" \
  --database "$TEST_DB" \
  --manual-cases "$ROOT/testing/manual/manual_test_cases.csv" \
  --output-dir "$REPORTS"

if [ "$NEWMAN_STATUS" -ne 0 ]; then
  echo "Newman exited with status $NEWMAN_STATUS; reports include observed failures." >&2
  exit "$NEWMAN_STATUS"
fi

echo "Phase 3 Newman run and isolated database checks completed."
