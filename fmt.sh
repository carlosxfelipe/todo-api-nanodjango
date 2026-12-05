#!/usr/bin/env bash
set -e

# 1. Lint & format Python code with Ruff
if [[ -x ".venv/bin/ruff" ]]; then
  echo "🐍 Formatting Python code (.venv/bin/ruff)..."
  .venv/bin/ruff check --fix .
  .venv/bin/ruff format .
elif command -v uv >/dev/null 2>&1; then
  echo "🐍 Formatting Python code (uv run ruff)..."
  uv run ruff check --fix .
  uv run ruff format .
elif command -v ruff >/dev/null 2>&1; then
  echo "🐍 Formatting Python code (ruff)..."
  ruff check --fix .
  ruff format .
elif command -v uvx >/dev/null 2>&1; then
  echo "🐍 Formatting Python code (uvx ruff)..."
  uvx ruff check --fix .
  uvx ruff format .
else
  echo "⚠️  Neither 'uv', 'ruff', nor 'uvx' found. Skipping Python formatting."
fi

# 2. Format JS, TS, TSX, CSS, and Markdown files with Prettier
format_prettier() {
  local runner=("$@")
  find . \
    \( -name "*.js" -o -name "*.ts" -o -name "*.tsx" -o -name "*.css" -o -name "*.md" \) \
    -not -path "*/.*" \
    -not -path "*/node_modules/*" \
    -not -path "./static/build/*" \
    -not -path "./static-collected/*" \
    -exec "${runner[@]}" --write {} +
}

if [[ -x "./node_modules/.bin/prettier" ]]; then
  echo "✨ Formatting JS/TS/TSX/CSS/MD files (local prettier)..."
  format_prettier "./node_modules/.bin/prettier"
elif command -v prettier >/dev/null 2>&1; then
  echo "✨ Formatting JS/TS/TSX/CSS/MD files (prettier)..."
  format_prettier "prettier"
elif command -v npx >/dev/null 2>&1; then
  echo "✨ Formatting JS/TS/TSX/CSS/MD files (npx prettier)..."
  format_prettier "npx" "--yes" "prettier"
else
  echo "⚠️  Neither 'prettier' nor 'npx' found. Skipping JS/TS/TSX/CSS/MD formatting."
fi

# 3. Format Shell scripts (prefers native shfmt, falls back to uvx)
if command -v shfmt >/dev/null 2>&1; then
  echo "📜 Formatting shell scripts (shfmt)..."
  find . -name "*.sh" -not -path "*/.*" -not -path "*/node_modules/*" -exec shfmt -i 2 -w {} +
elif command -v uvx >/dev/null 2>&1; then
  echo "📜 Formatting shell scripts (uvx shfmt-py)..."
  find . -name "*.sh" -not -path "*/.*" -not -path "*/node_modules/*" -exec uvx --from shfmt-py shfmt -i 2 -w {} +
else
  echo "⚠️  Neither 'shfmt' nor 'uvx' found. Install with: brew install shfmt"
fi

echo "✅ Done!"
