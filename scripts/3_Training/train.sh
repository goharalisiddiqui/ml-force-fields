#!/bin/bash
#SBATCH --partition=gpucloud
#SBATCH --nodes=1
#SBATCH --cpus-per-task=64
#SBATCH --gpus=1
#SBATCH --mem=60G
#SBATCH --time=12:00:00
#SBATCH --output=logs/training.log
#SBATCH --job-name="NequIP"

module load python/3.9-torch1.11-cuda
source .venv/bin/activate

run_directory=$1
system=$2

# Perform the training
srun nequip-train --warn-unused $run_directory/nequip_config.yaml

run_name="$system-nequip"

# Deploy the best model of the training session
nequip-deploy build --train-dir $run_directory/$run_name $run_directory/mlff_"$system"_deployed.pth