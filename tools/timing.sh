#!/bin/bash
set -e
cd "$(dirname "$0")/.."
ROOT="$PWD/tools/linux/root"
export LD_LIBRARY_PATH="$ROOT/usr/lib/x86_64-linux-gnu:${LD_LIBRARY_PATH:-}"
export PATH="$ROOT/usr/bin:$PATH"
nextpnr-ice40 --hx8k --package ct256 --json build/core_ice40.json --asc build/core_ice40.asc --pcf-allow-unconstrained --freq 10 >build/core_timing.log 2>&1
