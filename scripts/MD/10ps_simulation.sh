#!/bin/bash

#SBATCH --partition=microcloud
#SBATCH --nodes=1
#SBATCH --cpus-per-task=8
#SBATCH --mem=60G
#SBATCH --time=02:00:00
#SBATCH --output=logs/10ps.log
#SBATCH --job-name=10ps

source /mnt/projects/sne_students/B2024-GS-Anis-MLFFs_for_MOF_Applications/.venv/bin/activate
module load python/3.9-torch1.11-cuda
module load lammps/20240207-plumed

lmp -i input/input.lammps -var WORKDIR 10ps_simulation -var PATH_NEQUIP 10ps_simulation/it6_deployed.pth -var SEED 1 -l 10ps_simulation/lammps.log
