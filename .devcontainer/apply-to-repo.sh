#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

usage() {
  cat <<'EOF'
Usage: apply-to-repo.sh <target-git-repo-path> [--pycharm]

Copies this .devcontainer configuration into <target-git-repo-path>/.devcontainer
so you can open that repository as a standalone JetBrains Gateway DevContainer.

Options:
  --pycharm   Set JetBrains backend to PyCharm instead of IntelliJ (recommended for role repos).
EOF
}

if [ $# -lt 1 ]; then
  usage
  exit 1
fi

TARGET_REPO="$1"
BACKEND="IntelliJ"
if [ "${2:-}" = "--pycharm" ]; then
  BACKEND="PyCharm"
fi

if [ ! -d "${TARGET_REPO}" ]; then
  echo "Error: target directory '${TARGET_REPO}' does not exist." >&2
  exit 1
fi

mkdir -p "${TARGET_REPO}/.devcontainer"
cp "${SCRIPT_DIR}/Dockerfile" "${TARGET_REPO}/.devcontainer/Dockerfile"
cp "${SCRIPT_DIR}/devcontainer.json" "${TARGET_REPO}/.devcontainer/devcontainer.json"
cp "${SCRIPT_DIR}/init-host.sh" "${TARGET_REPO}/.devcontainer/init-host.sh"
cp "${SCRIPT_DIR}/post-create.sh" "${TARGET_REPO}/.devcontainer/post-create.sh"
chmod +x "${TARGET_REPO}/.devcontainer/init-host.sh" "${TARGET_REPO}/.devcontainer/post-create.sh"

if [ "${BACKEND}" = "PyCharm" ]; then
  if command -v jq >/dev/null 2>&1; then
    tmp="$(mktemp)"
    jq '.customizations.jetbrains.backend = "PyCharm"' "${TARGET_REPO}/.devcontainer/devcontainer.json" > "${tmp}"
    mv "${tmp}" "${TARGET_REPO}/.devcontainer/devcontainer.json"
  else
    sed -i.bak 's/"backend": "IntelliJ"/"backend": "PyCharm"/' "${TARGET_REPO}/.devcontainer/devcontainer.json"
    rm -f "${TARGET_REPO}/.devcontainer/devcontainer.json.bak"
  fi
fi

echo "Installed .devcontainer (backend: ${BACKEND}) into ${TARGET_REPO}/.devcontainer"
