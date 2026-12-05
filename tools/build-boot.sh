#!/bin/sh
# Build the scheduler and the freestanding guest without the Cargo registry.
set -eu

root=$(CDPATH='' cd -- "$(dirname -- "$0")/.." && pwd)
cd "$root"
cache=${XDG_CACHE_HOME:-"$HOME/.cache"}/sezgios
version=1.100.0
target=aarch64-unknown-none-softfloat
if [ -n "${SEZGI_RUSTC:-}" ]; then
    compiler=$SEZGI_RUSTC
elif [ -x "$cache/cargo/bin/rustup" ]; then
    compiler=$(RUSTUP_HOME="$cache/rustup" "$cache/cargo/bin/rustup" which --toolchain "$version" rustc)
else
    compiler=rustc
fi

case "$("$compiler" -V)" in
    "rustc $version "*) ;;
    *) echo "Rust $version required. Run: sh tools/boot-env.sh" >&2; exit 1 ;;
esac
libdir=$("$compiler" --target "$target" --print target-libdir)
if ! ls "$libdir"/libcore-*.rlib >/dev/null 2>&1; then
    echo "Missing Rust target $target. Run: sh tools/boot-env.sh" >&2
    exit 1
fi

out=target/sezgi-boot
case ${1:-serial} in
    serial) image=kernel.elf ;;
    screen) image=screen.elf ;;
    *) echo "Usage: sh tools/build-boot.sh [serial|screen]" >&2; exit 2 ;;
esac
mkdir -p "$out"
stage=$(mktemp -d "$out/build.XXXXXX")
trap 'rm -rf "$stage"' EXIT
set -- --target "$target" --edition 2021 -C panic=abort -C opt-level=s -C relocation-model=static --remap-path-prefix "$root=."
"$compiler" "$@" --crate-name sezgi_scheduler --crate-type rlib crates/scheduler/src/lib.rs -o "$stage/libsezgi_scheduler.rlib"
if [ "$image" = screen.elf ]; then
    set -- "$@" --cfg sezgi_screen
fi
"$compiler" "$@" --crate-name sezgi_boot --crate-type bin boot/main.rs \
    --extern "sezgi_scheduler=$stage/libsezgi_scheduler.rlib" -C link-arg=-Tboot/link.ld -o "$stage/kernel.elf"
mv "$stage/kernel.elf" "$out/$image"
printf '%s\n' "$out/$image"
