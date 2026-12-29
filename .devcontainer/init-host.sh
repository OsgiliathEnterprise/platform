#!/usr/bin/env bash
set -euo pipefail

# Ensure host mount sources exist before Docker/Podman starts the devcontainer,
# preventing bind-mount errors or root-owned placeholder directories.
mkdir -p \
  "${HOME}/.config/opencode" \
  "${HOME}/.local/share/opencode" \
  "${HOME}/.gemini/antigravity-cli" \
  "${HOME}/.ssh"

touch "${HOME}/.gitconfig"
