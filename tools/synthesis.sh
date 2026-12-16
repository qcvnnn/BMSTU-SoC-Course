#!/bin/bash
set -e
cd "$(dirname "$0")/.."
bash tools/ivl.sh yosys -Q -q -l build/synthesis.log -p 'read_verilog rtl/*.v; hierarchy -top soc_top; proc; opt; check -assert; synth -top soc_top; tee -o build/synthesis_stat.txt stat; write_json build/soc_netlist.json'
bash tools/ivl.sh yosys -Q -q -l build/core_ice40.log -p 'read_verilog rtl/*.v; synth_ice40 -top CPU_Core -json build/core_ice40.json; stat'
