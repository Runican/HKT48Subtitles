#!/usr/bin/env bash
# Single entrypoint: venvs are picked per stage inside split_overlap.py. Runs at nice 15.
set -euo pipefail
exec nice -n "${OVS_NICE:-15}" python3 "$(dirname "$(readlink -f "$0")")/split_overlap.py" "$@"
