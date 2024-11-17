#!/bin/bash
#SBATCH --partition=zencloud
#SBATCH --nodes=1
#SBATCH --ntasks=4
#SBATCH --cpus-per-task=8
#SBATCH --mem=60G
#SBATCH --time=30:00:00
#SBATCH --job-name=CP2K

# Load module
module load cp2k/9.1

export OMP_NUM_THREADS=8

export CP2K_DATA_DIR=$PWD/cp2k_sets
cd $1

echo "Running DFT calculation in $1"
echo "Running DFT calculation in $PWD"

# Run DFT calculation
srun -n 4 cp2k.psmp -o output.out -in Pd_cage.inp