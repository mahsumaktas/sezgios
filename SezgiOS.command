#!/bin/sh
# Finder opens this launcher in Terminal on macOS.
set -eu
cd "$(dirname "$0")"
export PATH="$PATH:/opt/homebrew/bin:/usr/local/bin"
sh tools/build-boot.sh
printf '%s\n' 'SezgiOS | help + Enter | Exit / Çıkış: Ctrl+A, X'
exec python3 tools/boot.py run
