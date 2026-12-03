#!/usr/bin/env bash
set -euo pipefail
sudo apt update
sudo apt install -y \
  build-essential cmake pkg-config git git-lfs acl \
  python3 python3-pip python3-venv python3-numpy python3-opencv \
  python3-gz-transport13 python3-gz-msgs10 \
  libgz-transport13-dev libgz-msgs10-dev libgz-sim8-dev

echo "Project system dependencies installed."
