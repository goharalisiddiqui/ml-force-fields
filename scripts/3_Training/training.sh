#!/bin/bash
#SBATCH --partition=gpucloud
#SBATCH --nodes=1
#SBATCH --cpus-per-task=64
#SBATCH --gpus=1
#SBATCH --mem=60G          
#SBATCH --time=12:00:00        
#SBATCH --output=logs/training.log
#SBATCH --job-name="NequIP"

source /mnt/projects/sne_students/B2024-GS-Anis-MLFFs_for_MOF_Applications/.venv/bin/activate
module load python/3.9-torch1.11-cuda

iteration=$1
# Write the configuration file
scripts/Training/nequip_config.py -n $iteration

# Perform the training
srun nequip-train runs/$iteration/nequip_config.yaml 

run_name="PalladiumCage-${iteration}"

# Deploy the best model of the training session
nequip-deploy build --train-dir runs/$iteration/$run_name runs/$iteration/it${iteration}_deployed.pth