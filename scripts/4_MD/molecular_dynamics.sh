#!/bin/bash

#SBATCH --partition=carlos
#SBATCH --nodes=1
#SBATCH --ntasks-per-node=1
#SBATCH --cpus-per-task=1
#SBATCH --mem=1G              
#SBATCH --time=3:00:00       
#SBATCH --output=logs/molecular_dynamics.log
#SBATCH --job-name=MD

source /mnt/projects/sne_students/B2024-GS-Anis-MLFFs_for_MOF_Applications/.venv/bin/activate
module load python/3.9-torch1.11-cuda
module load lammps/20240207-plumed

# Iteration number
iteration=$1
# Use of metadynamics [ON,OFF] (default = OFF)
metadynamics=${2:-OFF}
# Initial configuration of the simulation [REG,DIS] (default = REG)
reference=${3:-REG}
# Whether or not to use RESTART in PLUMED [YES, NO] (default = NO)
restart=${4:-NO}

previous_iteration=$(expr $iteration - 1)
# Create iteration folder and copy necessary files
mkdir runs/$iteration
cp runs/$previous_iteration/train.xyz runs/$iteration/train.xyz
cp runs/$previous_iteration/validate.xyz runs/$iteration/validate.xyz

# Run the simulations
sbatch --wait scripts/MD/molecular_dynamics_array.sh $iteration $metadynamics $reference $restart
