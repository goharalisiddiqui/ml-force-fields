#! /bin/bash

#Note: This script is for now intended just to be a record of the commands used for now. Do not run it as it will fail.


# Step 0: Initial relaxation
bash scripts/1_relaxation_convergence/relax_script.sh -i 0 -r run0

run_name="run4"
system_name="Pd-cage"
i=0
max_iter=10
while [ $i -lt $max_iter ]; do
    echo "Starting run $run_name ..."
    # Step 1: DFT runs
    bash scripts/2_DFT_calculations/dft_script.sh -i 1 -r $run_name -s $system_name
    # Step 2: Training MLFF
    bash scripts/3_Training/train_script.sh -r $run_name -i 0 -s $system_name
    # Step 3: MD
    bash scripts/4_MD/md_script.sh -r $run_name -i 0 -n 50 -s $system_name
    # Step 4: Analysis
    # Use notebook scripts/4_MD/analysis.ipynb to analyse the MD trajctories
    bash scripts/4_MD/postmd_script.sh -r $run_name -i 1 -s $system_name # To create the PDB trajectories and extract fail_frames from MD runs
    i=$((i+1))
done

