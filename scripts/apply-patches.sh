#!/usr/bin/env bash
set -euo pipefail
ROOT=$(cd "$(dirname "$0")/.." && pwd)
SOURCE=${1:?Usage: apply-patches.sh SOURCE_DIRECTORY}
cd "$SOURCE"
git apply --check "$ROOT/patches/0001-claude-policy.patch"
git apply "$ROOT/patches/0001-claude-policy.patch"
python3 "$ROOT/scripts/brand.py" "$PWD"
