#!/usr/bin/env bash
# Every GR5J run in the paper (Table 2 runs A-E plus the reversed split R and the shortened validation S).
set -euo pipefail
cd "$(dirname "$0")/.."
m() { Rscript code/04_model.R "$@" > "output/$(basename "$2").log" 2>&1; }
mkdir -p output
m data/ref/original_airgr_input_filled.csv output/validate_original_inputs input &
m data/model_input_hcdp250.csv            output/hcdp250_gr5j &
m data/model_input_hcdp_lyon_point.csv    output/hcdp_lyon_point_gr5j &
m data/model_input_gauge_P_hcdp_pet.csv   output/revD_gauge_P_hcdp_pet_A2 &
m data/model_input_gauge_shifted.csv      output/revF_gauge_shifted &
m data/model_input_hcdp250.csv            output/revC_split_reverse_B recompute reverse &
VAL_END=2024-03-02 m data/model_input_hcdp250.csv output/revE_val_end_2024 &
wait
Rscript code/07_benchmarks.R
