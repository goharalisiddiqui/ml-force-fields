#!/bin/bash

#SBATCH --partition=zencloud
#SBATCH --nodes=1
#SBATCH --cpus-per-task=24
#SBATCH --mem=60G
#SBATCH --time=30:00:00
#SBATCH --array=0-49%15
#SBATCH --output=logs/dft_array.log
#SBATCH --job-name=CP2K_A

export OMP_NUM_THREADS=20

iteration=$1
simulation_dir=$iteration/$SLURM_ARRAY_TASK_ID
cp2k.psmp -o $simulation_dir/output.out -in $simulation_dir/Pd_cage.inp


