#!/bin/sh
# Build the app pages, the app ZIPs and both SHA256SUMS files.
# Needs Rust 1.100.1 with wasm32-unknown-unknown, and Python 3. No downloads.
#
# Usage: sh tools/build-apps.sh          write every file that is out of step
#        sh tools/build-apps.sh --check  write nothing, exit 1 on any drift
# Exit 3 means the right Rust is missing.
set -eu

want=1.100.1
target=wasm32-unknown-unknown

case "$#:${1:-}" in
  0: | 1:--check) ;;
  *) echo 'Usage: sh tools/build-apps.sh [--check]' >&2; exit 2 ;;
esac

root="$(cd "$(dirname "$0")/.." && pwd)"
cd "$root"

have="$(rustc --version 2>/dev/null | cut -d ' ' -f 2)"
if [ "$have" != "$want" ]; then
  echo "build-apps: needs rustc $want, found ${have:-none}. Other versions give different bytes." >&2
  exit 3
fi
if [ ! -d "$(rustc --print target-libdir --target "$target")" ]; then
  echo "build-apps: rustc $want has no $target target. Add it first." >&2
  exit 3
fi

tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT
trap 'exit 1' HUP INT TERM

# Keep these flags the same as in apps/README.md.
# The path must stay plain core.rs, as the compiler writes it into the module.
for core in apps/*/core.rs; do
  app="$(basename "$(dirname "$core")")"
  (
    cd "apps/$app"
    rustc --edition=2021 --test -O core.rs -o "$tmp/test"
    "$tmp/test"
    rustc --edition=2021 --target "$target" --crate-type=cdylib \
      -C opt-level=z -C panic=abort -C strip=symbols core.rs -o "$tmp/$app.wasm"
  )
done

python3 tools/build_apps.py "$tmp" "$@"
