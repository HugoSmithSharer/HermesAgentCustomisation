#!/bin/bash
set -e

#=================Setup Git ===============
cat <<EOF > ~/.netrc
machine github.com
login $GITHUB_USERNAME
password $GITHUB_TOKEN
EOF

chmod 600 ~/.netrc
#==============Finish Setup Git =========

#=============Setup Github==============

echo "Installing GitHub CLI..."

apt-get update
apt-get install -y gh

gh --version

mkdir -p ~/home/.config/gh

cat > ~/home/.config/gh/hosts.yml <<EOF
github.com:
    oauth_token: $GITHUB_TOKEN
    user: $GITHUB_USERNAME
    git_protocol: https
EOF

gh auth status

#=================Finish Setup Github======================

#================Setup Python=============================
VENV_DIR="/opt/hermes/.venv"

apt-get install -y --no-install-recommends \
    ca-certificates \
    curl \
    python3 \
    python3-pip \
    python3-venv

if [ ! -x "$VENV_DIR/bin/python" ]; then
    python3 -m venv "$VENV_DIR"
fi

if ! "$VENV_DIR/bin/python" -m pip --version >/dev/null 2>&1; then
    "$VENV_DIR/bin/python" -m ensurepip --upgrade >/dev/null 2>&1 || true
fi

if ! "$VENV_DIR/bin/python" -m pip --version >/dev/null 2>&1; then
    rm -rf "$VENV_DIR"
    python3 -m venv "$VENV_DIR"
fi

if ! "$VENV_DIR/bin/python" -m pip --version >/dev/null 2>&1; then
    curl -fsSL https://bootstrap.pypa.io/get-pip.py -o /tmp/get-pip.py
    "$VENV_DIR/bin/python" /tmp/get-pip.py
    rm -f /tmp/get-pip.py
fi

"$VENV_DIR/bin/python" -m pip install --upgrade pip setuptools wheel

if [ -f /opt/data/skills/azure/azure-resource-group/requirements.txt ]; then
    "$VENV_DIR/bin/python" -m pip install -r /opt/data/skills/azure/azure-resource-group/requirements.txt
fi

if [ -f /opt/data/skills/azure/azure-static-web-app/requirements.txt ]; then
    "$VENV_DIR/bin/python" -m pip install -r /opt/data/skills/azure/azure-static-web-app/requirements.txt
fi

#=================Finish setup Python=======================

# Run original entrypoint.sh with all passed arguments
# /opt/hermes/docker/entrypoint.sh "$@"
exec /opt/hermes/docker/entrypoint.sh "$@"
