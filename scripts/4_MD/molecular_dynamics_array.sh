#!/bin/bash

#SBATCH --partition=zencloud
#SBATCH --nodes=1
#SBATCH --cpus-per-task=24
#SBATCH --mem=60G
#SBATCH --time=3:00:00
#SBATCH --array=0-49%15
#SBATCH --output=logs/molecular_dynamics_array.log
#SBATCH --job-name=MD_A

# Iteration number
iteration=$1
# Use of metadynamics [ON,OFF] (default = OFF)
metadynamics=${2:-OFF}
# Initial configuration of the simulation [REG,DIS] (default = REG)
reference=${3:-REG}
# Whether or not to use RESTART in PLUMED [YES, NO] (default = NO)
restart=${4:-NO}

previous_iteration=$(expr $iteration - 1)
# Simulation number
n=$SLURM_ARRAY_TASK_ID

simulation_directory=runs/$iteration/$n   

# Create simulation folder
mkdir -p $simulation_directory

# Copy template
cp input/plumed_input.dat $simulation_directory/plumed.dat

# Change template depending on the parameters

if [ "$metadynamics" = "OFF" ]; then 
    sed -i '3d' $simulation_directory/plumed.dat
    sed -i 's/,metad.bias//' $simulation_directory/plumed.dat
fi
if [ "$reference" = "DIS" ]; then
    cp input/pdcage_distorted.pdb $simulation_directory/structure.pdb
    cp input/pdcage_distorted.xyz $simulation_directory/structure.xyz
else
    cp input/initial_structure.xyz $simulation_directory/structure.xyz
    cp input/initial_structure.pdb $simulation_directory/structure.pdb
fi
if [ "$restart" = "YES" ]; then
    cp runs/$previous_iteration/$n/COLVAR $simulation_directory/COLVAR
    cp runs/$previous_iteration/$n/HILLS $simulation_directory/HILLS
    sed -i '1i RESTART' $simulation_directory/plumed.dat
fi
sed -i "s@SUBDIR@${simulation_directory}@g" "$simulation_directory/plumed.dat"

# Write data.lammps file
scripts/MD/lammps_write_data_input.py -d $simulation_directory

# Run the simulation
timeout 1800s lmp -i input/input.lammps -var WORKDIR $simulation_directory -var PATH_NEQUIP runs/$previous_iteration/it${previous_iteration}_deployed.pth -var SEED $((n + 1)) -l $simulation_directory/lammps.log