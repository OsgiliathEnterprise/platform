#!/usr/bin/env bash
set -euo pipefail

echo "=== DevContainer Runtime Check ==="
uv --version
python3.13 --version
podman --version

if command -v opencode >/dev/null 2>&1; then
  opencode --version || true
else
  echo "WARNING: opencode binary not found on PATH"
fi

if command -v agy >/dev/null 2>&1; then
  agy --version || true
else
  echo "WARNING: agy binary not found on PATH"
fi

if [ -f ".opencode/package.json" ] && command -v npm >/dev/null 2>&1; then
  echo "Installing .opencode plugin dependencies..."
  npm --prefix .opencode ci --no-audit --no-fund || true
fi

echo "=== Ready ==="
echo "Examples:"
echo "  uv tool run --python 3.13 --with tox tox -e lint"
echo "  uv tool run --python 3.13 --with tox tox -e test-exec"
echo "  opencode"
echo "  agy"
