#!/bin/bash

#SBATCH --partition=zencloud
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=8
#SBATCH --mem=20G
#SBATCH --time=3:00:00
#SBATCH --job-name=MD

# Iteration number
# iteration=$1
# Use of metadynamics [ON,OFF] (default = OFF)
# metadynamics=${2:-OFF}
# Initial configuration of the simulation [REG,DIS] (default = REG)
# reference=${3:-REG}
# Whether or not to use RESTART in PLUMED [YES, NO] (default = NO)
# restart=${4:-NO}

# previous_iteration=$(expr $iteration - 1)
# Simulation number
# n=$SLURM_ARRAY_TASK_ID

# simulation_directory=runs/$iteration/$n

# Create simulation folder
# mkdir -p $simulation_directory

# Copy template
# cp input/plumed_input.dat $simulation_directory/plumed.dat

# Change template depending on the parameters

# if [ "$metadynamics" = "OFF" ]; then
#     sed -i '3d' $simulation_directory/plumed.dat
#     sed -i 's/,metad.bias//' $simulation_directory/plumed.dat
# fi
# if [ "$reference" = "DIS" ]; then
#     cp input/pdcage_distorted.pdb $simulation_directory/structure.pdb
#     cp input/pdcage_distorted.xyz $simulation_directory/structure.xyz
# else
#     cp input/initial_structure.xyz $simulation_directory/structure.xyz
#     cp input/initial_structure.pdb $simulation_directory/structure.pdb
# fi
# if [ "$restart" = "YES" ]; then
#     cp runs/$previous_iteration/$n/COLVAR $simulation_directory/COLVAR
#     cp runs/$previous_iteration/$n/HILLS $simulation_directory/HILLS
#     sed -i '1i RESTART' $simulation_directory/plumed.dat
# fi
# sed -i "s@SUBDIR@${simulation_directory}@g" "$simulation_directory/plumed.dat"


walker_directory=$1
mlff_file=$2
seed=$3

module load lammps/20240207-plumed
# module load python/3.9-torch1.11-cuda
# source .venv/bin/activate

# echo "Running LAMMPS details:"
# echo "Walker directory: $walker_directory"
# echo "MLFF file: $mlff_file"
# echo "Seed: $seed"

export OMP_NUM_THREADS=$SLURM_CPUS_PER_TASK
# Run the simulation
lmp -i input/input.lammps \
    -var WORKDIR $walker_directory \
    -var PATH_NEQUIP $mlff_file \
    -var SEED $seed \
    -l $walker_directory/lammps.log


# lmp -i input/input.lammps -var WORKDIR runs/run4/0/md/0/ -var PATH_NEQUIP runs/run4/0/mlff/mlff_Pd-cage_deployed.pth -var SEED 42

