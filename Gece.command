#!/bin/sh
set -eu
cd "$(dirname "$0")"
export PYTHONDONTWRITEBYTECODE=1
# Finder may start Terminal without the interactive Homebrew path needed by QEMU.
export PATH="/opt/homebrew/bin:/usr/bin:/bin:/usr/sbin:/sbin"
exec /usr/bin/caffeinate -i /usr/bin/python3 -I -B -u tools/gece.py "$@"
