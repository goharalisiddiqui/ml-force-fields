#!/bin/bash
#SBATCH --partition=gpucloud             
#SBATCH --nodes=1                         
#SBATCH --ntasks-per-node=1                
#SBATCH --cpus-per-task=64                
#SBATCH --gpus=1                          
#SBATCH --mem=64G                          
#SBATCH --time=5-00:00:00                
#SBATCH --output=logs/hyperparameters.log       
#SBATCH --job-name=HyperPar            

module load python/3.9-torch1.11-cuda 

# Create the directory and store the necessary files
mkdir Hyperparameters
cp runs/6/train.xyz Hyperparameters/train.xyz
cp runs/6/validate.xyz Hyperparameters/validate.xyz
cp input/tuning_template.yaml Hyperparameters/tuning_template.yaml

source /mnt/projects/sne_students/B2024-GS-Anis-MLFFs_for_MOF_Applications/.venv/bin/activate


# Run the optimization
python scripts/Training/optuna_hyperparameters.py
