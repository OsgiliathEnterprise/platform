#!/usr/bin/env bash
# scan-sources.sh — extract mechanical facts from the platform codebase for documentation updates.
#
# Output sections (stdout):
#   == ROLE CATALOG ==        role, version, description (galaxy.yml; README first line as fallback)
#   == VARIABLES: <role> ==   variable, default value, comment (defaults/main.yml top-level keys)
#   == PLAYBOOKS ==           playbook name + first meaningful line
#   == DIRECTORY TREE ==      repository layout to depth 2
#
# Usage: scan-sources.sh [repo-root]   (default: resolved from script location)

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="${1:-$(cd "$SCRIPT_DIR/../../../.." && pwd)}"
ROLES_DIR="$REPO_ROOT/ansible/roles"
ANSIBLE_DIR="$REPO_ROOT/ansible"

if [ ! -d "$ROLES_DIR" ]; then
  echo "ERROR: roles directory not found at $ROLES_DIR (repo root: $REPO_ROOT)" >&2
  exit 1
fi

# --- helpers -----------------------------------------------------------------

# Keep generated documentation free of personal email addresses while preserving
# non-email values such as container image digest references.
sanitize_emails() {
  sed -E 's/[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}/<contact-email>/g'
}

# Extract a top-level scalar field from a simple YAML file, stripping quotes.
yaml_field() { # <file> <field>
  local v
  v="$(sed -n "s/^$2:[[:space:]]*//p" "$1" | head -1)"
  v="${v%\"}"; v="${v#\"}"
  v="${v%\'}"; v="${v#\'}"
  printf '%s' "$v"
}

# First non-empty, non-comment line of a file, truncated to 80 chars.
first_line() { # <file>
  sed -n '/^[^#[:space:]]/p' "$1" 2>/dev/null | head -1 | cut -c1-80
}

# --- role catalog ------------------------------------------------------------

echo "== ROLE CATALOG =="
printf '%s\t%s\t%s\n' "role" "version" "description"
for role_dir in "$ROLES_DIR"/tcharl.*/; do
  [ -d "$role_dir" ] || continue
  role_name="$(basename "$role_dir")"
  [ "$role_name" = "tcharl.test_role" ] && continue
  galaxy="$role_dir/galaxy.yml"
  version=""
  description=""
  if [ -f "$galaxy" ]; then
    version="$(yaml_field "$galaxy" "version")"
    description="$(yaml_field "$galaxy" "description")"
  fi
  if [ -z "$description" ] && [ -f "$role_dir/README.md" ]; then
    description="$(first_line "$role_dir/README.md")"
  fi
  component=""
  if [ -f "$role_dir/docs/antora.yml" ]; then
    component="$(yaml_field "$role_dir/docs/antora.yml" "name")"
  fi
  if [ -n "$component" ]; then
    role_ref="xref:${component}::index.adoc[\`${role_name}\`]"
  else
    role_ref="\`${role_name}\`"
  fi
  printf '%s\t%s\t%s\n' "$role_ref" "${version:--}" "${description:--}"
done

# --- per-role variable tables -------------------------------------------------

for defaults in "$ROLES_DIR"/tcharl.*/defaults/main.yml; do
  [ -f "$defaults" ] || continue
  role="$(basename "$(dirname "$(dirname "$defaults")")")"
  [ "$role" = "tcharl.test_role" ] && continue
  echo ""
  echo "== VARIABLES: $role =="
  printf '%s\t%s\t%s\n' "variable" "default" "comment"
  awk '
    function flush() {
      if (key == "") return
      v = (val != "" ? val : cont)
      if (v == "") v = "-"
      if (v ~ /^[{[]/) v = "(nested block)"
      gsub(/[[:space:]]+/, " ", v); sub(/ $/, "", v)
      if (length(v) > 110) v = substr(v, 1, 107) "..."
      d = (inline != "" ? inline : (sblk != "" ? sblk : "-"))
      if (length(d) > 240) d = substr(d, 1, 237) "..."
      gsub(/\t/, " ", v); gsub(/\t/, " ", d)
      gsub(/\|/, "\\|", v); gsub(/\|/, "\\|", d)
      printf "%s\t%s\t%s\n", key, v, d
      key = ""; val = ""; inline = ""; cont = ""; sblk = ""
    }
    /^[[:space:]]*#/ {
      c = $0; sub(/^[[:space:]]*#[[:space:]]*/, "", c)
      if (c ~ /^[[:space:]]*$/ || c ~ /^[-=]+$/ || c ~ /^--/) { pend = ""; next }
      pend = (pend == "" ? c : pend " " c)
      next
    }
    /^[A-Za-z_][A-Za-z0-9_]*:/ {
      flush()
      key = $1; sub(/:.*/, "", key)
      sblk = pend; pend = ""
      val = $0; sub(/^[^:]*:[[:space:]]*/, "", val)
      if (match(val, /[[:space:]]+#[[:space:]].*$/)) {
        inline = substr(val, RSTART, RLENGTH)
        sub(/^[[:space:]]+#[[:space:]]*/, "", inline)
        sub(/[[:space:]]+#[[:space:]].*$/, "", val)
      }
      next
    }
    /^[[:space:]]+/ {
      if (key != "" && val == "") {
        t = $0; gsub(/^[[:space:]]+|[[:space:]]+$/, "", t)
        if (t !~ /^#/) cont = (cont == "" ? t : cont " " t)
      }
      next
    }
    { flush(); pend = "" }
    END { flush() }
  ' "$defaults" | sanitize_emails
done

# --- playbook list -------------------------------------------------------------

echo ""
echo "== PLAYBOOKS =="
printf '%s\t%s\n' "playbook" "summary"
for pb in "$ANSIBLE_DIR"/*.yml; do
  [ -f "$pb" ] || continue
  printf '%s\t%s\n' "$(basename "$pb")" "$(first_line "$pb")"
done

# --- directory tree ------------------------------------------------------------

echo ""
echo "== DIRECTORY TREE =="
(cd "$REPO_ROOT" && find . -maxdepth 2 \
  \( -name .git -o -name target -o -name node_modules -o -name .idea \) -prune \
  -o -print | sed 's|^\./||' | sort)
