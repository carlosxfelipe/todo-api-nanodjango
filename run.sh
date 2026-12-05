#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

HOST="${HOST:-0.0.0.0}"
PORT="${PORT:-3000}"

find_listening_pids() {
  if command -v lsof >/dev/null 2>&1; then
    lsof -tiTCP:"$PORT" -sTCP:LISTEN 2>/dev/null || true
  elif command -v fuser >/dev/null 2>&1; then
    fuser -n tcp "$PORT" 2>/dev/null | tr -s ' ' '\n' | grep -E '^[0-9]+$' || true
  elif command -v ss >/dev/null 2>&1; then
    ss -lptn "sport = :$PORT" 2>/dev/null | grep -oE 'pid=[0-9]+' | cut -d= -f2 | sort -u || true
  else
    echo "⚠️  Neither lsof, fuser, nor ss found; skipping port check." >&2
  fi
}

free_port() {
  local pids
  pids="$(find_listening_pids)"
  if [[ -z "$pids" ]]; then
    return 0
  fi

  echo "🔌 Port $PORT is in use (PID(s): $(echo "$pids" | tr '\n' ' ')). Stopping..."
  for pid in $pids; do
    kill -TERM "$pid" 2>/dev/null || true
  done

  for _ in {1..30}; do
    pids="$(find_listening_pids)"
    if [[ -z "$pids" ]]; then
      echo "✅ Port $PORT is now free."
      return 0
    fi
    sleep 0.1
  done

  echo "⚡ Force-killing remaining process(es) on port $PORT..."
  for pid in $pids; do
    if ! kill -KILL "$pid" 2>/dev/null; then
      echo "❌ Failed to stop PID $pid on port $PORT (check permissions)." >&2
      exit 1
    fi
  done

  sleep 0.2
  if [[ -n "$(find_listening_pids)" ]]; then
    echo "❌ Port $PORT is still occupied." >&2
    exit 1
  fi
  echo "✅ Port $PORT is now free."
}

ensure_frontend_build() {
  if [[ -n "${VITE_DEV_SERVER:-}" || ! -f "package.json" ]]; then
    return 0
  fi

  local manifest="static/build/manifest.json"
  local needs_build=0
  if [[ ! -f "$manifest" ]]; then
    needs_build=1
  elif [[ -n "$(find resources vite.config.ts package.json -newer "$manifest" 2>/dev/null | head -n 1)" ]]; then
    needs_build=1
  fi

  if [[ "$needs_build" -eq 0 ]]; then
    return 0
  fi

  if ! command -v npm >/dev/null 2>&1; then
    echo "⚠️  'npm' not found and frontend assets need building. Skipping build." >&2
    return 0
  fi

  if [[ ! -d "node_modules" ]]; then
    echo "📦 Installing frontend dependencies (npm install)..."
    npm install
  fi

  echo "🏗️  Building frontend assets (npm run build)..."
  npm run build
}

free_port
ensure_frontend_build
echo "🚀 Starting nanodjango Todo API on http://${HOST}:${PORT}..."
if [[ $# -eq 0 ]]; then
  exec uv run python app.py run "${HOST}:${PORT}"
else
  exec uv run python app.py "$@"
fi
