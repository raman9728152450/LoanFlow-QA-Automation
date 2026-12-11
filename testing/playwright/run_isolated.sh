#!/bin/bash
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
cd "$ROOT"
PW_DIR="$ROOT/testing/playwright"
PYTHON="${PYTHON:-$ROOT/.venv/bin/python}"
if [ ! -x "$PYTHON" ]; then
  PYTHON="$(command -v python3 || command -v python || true)"
fi
if [ -z "$PYTHON" ]; then
  echo "Python was not found; install Python 3.12 or set PYTHON to its executable." >&2
  exit 1
fi
TMP_DIR="$(mktemp -d "${TMPDIR:-/tmp}/loanflow-phase4.XXXXXX")"
API_PID=""
FRONTEND_PID=""
TEST_STATUS=0

cleanup() {
  if [ -n "$FRONTEND_PID" ] && kill -0 "$FRONTEND_PID" 2>/dev/null; then
    kill "$FRONTEND_PID"
    wait "$FRONTEND_PID" 2>/dev/null || true
  fi
  if [ -n "$API_PID" ] && kill -0 "$API_PID" 2>/dev/null; then
    kill "$API_PID"
    wait "$API_PID" 2>/dev/null || true
  fi
  rm -rf "$TMP_DIR"
}
trap cleanup EXIT INT TERM

SOURCE_DB="$ROOT/loanflow_demo.db"
TEST_DB="$TMP_DIR/loanflow_phase4.sqlite"
API_LOG="$TMP_DIR/api.log"
FRONTEND_LOG="$TMP_DIR/frontend.log"
TEST_JWT_SECRET="$("$PYTHON" -c 'import secrets; print(secrets.token_urlsafe(48))')"

if ! "$PYTHON" -c 'import uvicorn' >/dev/null 2>&1; then
  echo "Uvicorn is not installed for $PYTHON; install the backend requirements first." >&2
  exit 1
fi
if [ ! -x "$ROOT/frontend/node_modules/.bin/vite" ]; then
  echo "Frontend dependencies are missing; install them in frontend/ first." >&2
  exit 1
fi
if [ ! -x "$PW_DIR/node_modules/.bin/playwright" ]; then
  echo "Playwright dependencies are missing; run npm install in testing/playwright/." >&2
  exit 1
fi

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
print("Created fresh isolated Playwright database; no project database was read.")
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
copy = sqlite3.connect(f"file:{target}?mode=ro", uri=True)
try:
    result = copy.execute("PRAGMA integrity_check").fetchone()[0]
finally:
    copy.close()
if result != "ok":
    raise SystemExit(f"QA snapshot integrity failed: {result}")
print("Isolated Phase 4 database snapshot created and verified; source opened read-only.")
PY
else
  echo "Unsupported LOANFLOW_TEST_DB_MODE: $DB_MODE (use snapshot or fresh)" >&2
  exit 1
fi

read -r API_PORT FRONTEND_PORT < <("$PYTHON" - <<'PY'
import socket
ports = []
for _ in range(2):
    sock = socket.socket()
    sock.bind(("127.0.0.1", 0))
    ports.append(sock.getsockname()[1])
    sock.close()
print(*ports)
PY
)

APP_ENV=ci \
DATABASE_URL="sqlite:///$TEST_DB" JWT_SECRET_KEY="$TEST_JWT_SECRET" \
PYTHONPATH="$ROOT" \
  "$PYTHON" -m uvicorn app.main:app --host 127.0.0.1 --port "$API_PORT" >"$API_LOG" 2>&1 &
API_PID=$!

(
  cd "$ROOT/frontend"
  exec env LOANFLOW_BACKEND_URL="http://127.0.0.1:$API_PORT" \
    "$ROOT/frontend/node_modules/.bin/vite" --host 127.0.0.1 --port "$FRONTEND_PORT" --strictPort
) >"$FRONTEND_LOG" 2>&1 &
FRONTEND_PID=$!

wait_for_url() {
  local url="$1"
  local pid="$2"
  local log="$3"
  for _ in $(seq 1 50); do
    if curl -fsS "$url" >/dev/null 2>&1; then return 0; fi
    if ! kill -0 "$pid" 2>/dev/null; then cat "$log" >&2; return 1; fi
    sleep 0.4
  done
  cat "$log" >&2
  return 1
}

wait_for_url "http://127.0.0.1:$API_PORT/health" "$API_PID" "$API_LOG"
wait_for_url "http://127.0.0.1:$FRONTEND_PORT/" "$FRONTEND_PID" "$FRONTEND_LOG"

cd "$PW_DIR"
set +e
PLAYWRIGHT_BASE_URL="http://127.0.0.1:$FRONTEND_PORT" \
PLAYWRIGHT_API_URL="http://127.0.0.1:$API_PORT" \
PLAYWRIGHT_TEST_JWT_SECRET="$TEST_JWT_SECRET" \
  ./node_modules/.bin/playwright test "$@"
TEST_STATUS=$?
set -e

echo "Phase 4 completed. HTML report: $PW_DIR/playwright-report/index.html"
echo "Failure artifacts, if any, are under $PW_DIR/test-results/artifacts."
exit "$TEST_STATUS"
