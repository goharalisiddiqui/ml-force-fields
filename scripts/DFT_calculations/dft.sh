#!/bin/bash
#SBATCH --partition=carlos
#SBATCH --nodes=1
#SBATCH --ntasks-per-node=1
#SBATCH --cpus-per-task=1
#SBATCH --mem=10G          
#SBATCH --time=30:00:00          
#SBATCH --output=logs/dft.log
#SBATCH --job-name=DFT


# Load module
module load cp2k/9.1

# Iteration number
iteration=$1
# Convergence threshold of SCF 
threshold=${2:-1e-03}

if [ "$iteration" -eq 0 ]; then
    # Create the directory
    mkdir runs/$iteration
    # Create the initial samples
    scripts/DFT_calculations/cp2k_sample_initial_config.py
fi

# Create input file
scripts/DFT_calculations/cp2k_input.py -n "$iteration" -c "$threshold"

# Run the calculations in parallel
sbatch --wait scripts/DFT_calculations/dft_array.sh runs/$iteration

# Extract data from the output file
scripts/DFT_calculations/extract_data.py -i runs/$iteration
