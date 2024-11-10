#!/bin/bash
#SBATCH --partition=zencloud
#SBATCH --nodes=1
#SBATCH --cpus-per-task=24
#SBATCH --mem=60G           
#SBATCH --time=12:00:00          
#SBATCH --output=logs/DFT_distorted.log
#SBATCH --job-name=CP2K

export OMP_NUM_THREADS=20

# Load module
module load cp2k/9.1

# Copy structure file
cp input/pdcage_distorted.xyz DFT_distorted_configuration/structure.xyz

# Create input file
scripts/DFT_calculations/cp2k_input.py -p DFT_distorted_configuration

# Run DFT calculation
cp2k.psmp -o DFT_distorted_configuration/output.out -in DFT_distorted_configuration/Pd_cage.inp

# Extract data from the output file
scripts/DFT_calculations/extract_data.py -p DFT_distorted_configuration
