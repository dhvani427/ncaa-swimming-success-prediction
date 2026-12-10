#!/usr/bin/env bash
# Rebuild all outputs from saved checkpoints (no network).
set -eu
cd "$(dirname "$0")/.."
.venv/bin/python crawler/sc_build.py
.venv/bin/python crawler/extend_offline.py
.venv/bin/python crawler/merge_duplicates.py
