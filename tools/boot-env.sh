#!/bin/sh
# Install a fixed cross-compiler in a private cache. Executing this script
# leaves the user's default rustc, Cargo configuration and shell PATH intact.
set -eu

cache=${XDG_CACHE_HOME:-"$HOME/.cache"}/sezgios
export CARGO_HOME="$cache/cargo" RUSTUP_HOME="$cache/rustup"
rustup="$CARGO_HOME/bin/rustup"
version=1.100.0
target=aarch64-unknown-none-softfloat

if [ ! -x "$rustup" ]; then
    case "$(uname -s)/$(uname -m)" in
        Darwin/arm64) host=aarch64-apple-darwin; digest=63752a1919a3a4793173ec70f8f212621a7ce38ba6a246095984482f4de20f9f ;;
        Darwin/x86_64) host=x86_64-apple-darwin; digest=bc107f1fb0228de7fa32413c89c1b305cea9cd256e94b01150cd054128145429 ;;
        Linux/aarch64) host=aarch64-unknown-linux-gnu; digest=9f608c142e0e38a78957d0661ba1dfaf0b6fb37184cfaa4b9a0aa57af6184282 ;;
        Linux/x86_64) host=x86_64-unknown-linux-gnu; digest=b1c8cb14e30889e7e2999e6b69e62d9e9b9ffc0f4df8180564d306d9680e6c55 ;;
        *) echo "Supply SEZGI_RUSTC pointing to Rust $version with target $target on this host." >&2; exit 1 ;;
    esac
    scratch=$(mktemp -d)
    trap 'rm -rf "$scratch"' EXIT
    curl --fail --silent --show-error --location "https://static.rust-lang.org/rustup/archive/1.29.3/$host/rustup-init" -o "$scratch/rustup-init"
    python3 - "$scratch/rustup-init" "$digest" <<'PY'
import hashlib
import sys
from pathlib import Path

if hashlib.sha256(Path(sys.argv[1]).read_bytes()).hexdigest() != sys.argv[2]:
    sys.exit("rustup-init SHA-256 mismatch")
PY
    chmod 700 "$scratch/rustup-init"
    RUSTUP_INIT_SKIP_PATH_CHECK=yes "$scratch/rustup-init" -y --no-modify-path --default-toolchain none
fi

"$rustup" toolchain install "$version" --profile minimal --target "$target" --no-self-update
"$rustup" run "$version" rustc -Vv
