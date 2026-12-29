#!/usr/bin/env bash
# render-diagrams.sh — compile the Structurizr DSL workspace to SVG diagrams.
#
# Pipeline: structurizr-cli export -f dot -> per-view .dot files -> graphviz `dot -Tsvg` -> SVGs.
# (The standard CLI release has no direct svg/png format; DOT + Graphviz is the supported path.)
#
# Defaults (design D4):
#   DSL source : <repo-root>/docs/diagrams/workspace.dsl
#   SVG output : <repo-root>/docs/modules/ROOT/images/diagrams/
#
# Usage: render-diagrams.sh [dsl-path] [output-dir]
# Env:   STRUCTURIZR_CLI — path to the CLI executable (default: `structurizr-cli` on PATH)

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/../../../.." && pwd)"

DSL_PATH="${1:-$REPO_ROOT/docs/diagrams/workspace.dsl}"
OUT_DIR="${2:-$REPO_ROOT/docs/modules/ROOT/images/diagrams}"

# --- graceful no-op when the DSL does not exist yet ----------------------------

if [ ! -f "$DSL_PATH" ]; then
  echo "No Structurizr DSL at $DSL_PATH — nothing to render (report-only, exiting cleanly)."
  exit 0
fi

# --- dependency detection ------------------------------------------------------

CLI="${STRUCTURIZR_CLI:-structurizr-cli}"

if ! command -v "$CLI" >/dev/null 2>&1; then
  cat >&2 <<'EOF'
ERROR: structurizr-cli not found. Install it:
  curl -sL https://github.com/structurizr/cli/releases/latest/download/structurizr-cli.zip -o /tmp/structurizr-cli.zip
  unzip /tmp/structurizr-cli.zip -d ~/.local/share/structurizr-cli
  ln -sf ~/.local/share/structurizr-cli/structurizr.sh ~/.local/bin/structurizr-cli   # ensure ~/.local/bin is on PATH
Or point STRUCTURIZR_CLI at an existing CLI executable.
EOF
  exit 2
fi

if ! command -v java >/dev/null 2>&1; then
  echo "ERROR: java not found (required by structurizr-cli). Install a JDK, e.g.: brew install openjdk" >&2
  exit 2
fi

if ! command -v dot >/dev/null 2>&1; then
  echo "ERROR: graphviz `dot` not found (required to convert .dot files to SVG). Install it, e.g.: brew install graphviz" >&2
  exit 2
fi

# --- compile -------------------------------------------------------------------

mkdir -p "$OUT_DIR"
TMP_DOT_DIR="$(mktemp -d)"
trap 'rm -rf "$TMP_DOT_DIR"' EXIT

echo "Compiling $DSL_PATH -> $OUT_DIR"
"$CLI" export --format dot --output "$TMP_DOT_DIR" --workspace "$DSL_PATH"

count=0
for dot_file in "$TMP_DOT_DIR"/*.dot; do
  [ -f "$dot_file" ] || continue
  svg_file="$OUT_DIR/$(basename "${dot_file%.dot}").svg"
  dot -Tsvg "$dot_file" -o "$svg_file"
  echo "  rendered: $(basename "$svg_file")"
  count=$((count + 1))
done

if [ "$count" -eq 0 ]; then
  echo "WARNING: no views were exported from $DSL_PATH (check that the workspace defines at least one view)." >&2
  exit 1
fi

echo "Done: $count SVG diagram(s) in $OUT_DIR"
