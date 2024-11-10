#!/bin/bash

#SBATCH --partition=gpucloud
#SBATCH --nodes=1
#SBATCH --cpus-per-task=64
#SBATCH --gpus=1
#SBATCH --mem=60G          
#SBATCH --time=12:00:00        
#SBATCH --output=logs/evaluation.log
#SBATCH --job-name="Eval"

source /mnt/projects/sne_students/B2024-GS-Anis-MLFFs_for_MOF_Applications/.venv/bin/activate
module load python/3.9-torch1.11-cuda

for i in {0..6}; do
    nequip-evaluate --model "runs/${i}/it${i}_deployed.pth" --dataset-config aimd/config_eval.yaml --metrics-config aimd/config_eval.yaml
done