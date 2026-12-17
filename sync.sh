#!/usr/bin/env bash
# Wrapper: the installer lives in sync.py (Python 3, stdlib only). See: ./sync.sh --help
set -euo pipefail
command -v python3 >/dev/null || { echo "error: python3 is required" >&2; exit 1; }
exec python3 "$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/sync.py" "$@"
