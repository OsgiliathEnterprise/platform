FROM mcr.microsoft.com/devcontainers/base:ubuntu-24.04

SHELL ["/bin/bash", "-o", "pipefail", "-c"]

ENV DEBIAN_FRONTEND=noninteractive \
    UV_PYTHON_INSTALL_DIR=/usr/local/share/uv/python \
    UV_TOOL_DIR=/usr/local/share/uv/tools \
    UV_TOOL_BIN_DIR=/usr/local/bin \
    PATH="/usr/local/bin:${PATH}"

# System dependencies for Molecule (Podman + systemd), Ansible, and Python builds
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    ca-certificates \
    crun \
    curl \
    fuse-overlayfs \
    git \
    iproute2 \
    iptables \
    jq \
    libffi-dev \
    libssl-dev \
    openssh-client \
    podman \
    python3-dev \
    rsync \
    slirp4netns \
    sshpass \
    uidmap \
    unzip \
    yamllint \
    && rm -rf /var/lib/apt/lists/*

# Configure Podman to run reliably inside a privileged devcontainer (no systemd PID 1)
RUN mkdir -p /etc/containers && \
    printf '[engine]\ncgroup_manager = "cgroupfs"\nevents_logger = "file"\n' > /etc/containers/containers.conf && \
    printf '[storage]\ndriver = "overlay"\nrunroot = "/run/containers/storage"\ngraphroot = "/var/lib/containers/storage"\n\n[storage.options.overlay]\nmount_program = "/usr/bin/fuse-overlayfs"\n' > /etc/containers/storage.conf

# Install uv / uvx and Python 3.13 + tox
COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /usr/local/bin/
RUN uv python install 3.13 && \
    ln -sf "$(uv python find 3.13)" /usr/local/bin/python3.13 && \
    uv tool install --python 3.13 tox --with tox-uv

# Install OpenCode CLI
RUN curl -fsSL https://opencode.ai/v2/install | bash && \
    if [ -x /root/.opencode/bin/opencode ]; then \
        mv /root/.opencode/bin/opencode /usr/local/bin/opencode; \
    fi

# Install Google Antigravity CLI (agy)
RUN curl -fsSL https://antigravity.google/cli/install.sh | bash -s -- --skip-path && \
    if [ -x /root/.local/bin/agy ]; then \
        mv /root/.local/bin/agy /usr/local/bin/agy; \
    fi
