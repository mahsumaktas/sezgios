#!/bin/sh
set -eu
cd "$(dirname "$0")"
export PYTHONDONTWRITEBYTECODE=1
exec /usr/bin/caffeinate -i /usr/bin/python3 -I -B -u tools/gece.py "$@"
