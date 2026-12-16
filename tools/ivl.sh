#!/bin/bash
set -e
cd "$(dirname "$0")/.."
ROOT="$PWD/tools/linux/root"
if [ ! -d "$ROOT" ]; then exec "$@"; fi
export LD_LIBRARY_PATH="$ROOT/usr/lib/x86_64-linux-gnu:${LD_LIBRARY_PATH:-}"
export PATH="$ROOT/usr/bin:$PATH"
case "$1" in
  iverilog) shift; exec "$ROOT/usr/bin/iverilog" -B "$ROOT/usr/lib/x86_64-linux-gnu/ivl" "$@";;
  vvp) shift; exec "$ROOT/usr/bin/vvp" -M "$ROOT/usr/lib/x86_64-linux-gnu/ivl" "$@";;
  yosys) shift; exec "$ROOT/usr/bin/yosys" "$@";;
esac
