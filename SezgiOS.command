#!/bin/sh
# Finder opens this launcher in Terminal on macOS.
set -eu
cd "$(dirname "$0")"
export PATH="$PATH:/opt/homebrew/bin:/usr/local/bin"
sh tools/build-boot.sh screen
printf '%s\n' 'SezgiOS | Terminal: help, tasks, save 42, load | Exit / Çıkış: Ctrl+A, x'
exec python3 tools/boot.py run --screen
