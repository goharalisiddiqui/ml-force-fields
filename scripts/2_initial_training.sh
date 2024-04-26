#!/bin/bash

#SBATCH --partition=gpucloud
#SBATCH --nodes=1
#SBATCH --ntasks-per-node=1
#SBATCH --cpus-per-task=16
#SBATCH --gpus=1
#SBATCH --mem=64G               # Memory limit. [1-999][K|M|G|T]
#SBATCH --time=5:00:00          # Time limit. [[days-]hh:]mm[:ss]

### configure file to store console output.
### Write output to /dev/null to discard output
#SBATCH --output=nequip.log

### configure email notifications
### mail types: BEGIN,END,FAIL,TIME_LIMIT,TIME_LIMIT_90,TIME_LIMIT_80
#SBATCH --mail-user=steffen.wedig@tum.de
#SBATCH --mail-type=END,FAIL,TIME_LIMIT

### give your job a name (and maybe a comment) to find it in the queue
#SBATCH --job-name=MLFF
#SBATCH --comment="Training ML FF nequip on Ui066 DFT Data"

### load environment modules
module load lammps/20240207-plumed-nequip-test
module load python/3.9-torch1.11-cuda
source /mnt/projects/sne_students/I2024-GS-Steffen-MLFF/.venv/bin/activate
#export OMP_NUM_THREADS=${SLURM_CPUS_PER_TASK}


nequip_overwrite_template.py -d 0 -c input/training_template.yaml

#launch nequip training
srun nequip-train 0/nequip_config.yaml
# evaluate and build

nequip-deploy build --train-dir 0/UiO66 0/it0_deployed.pth
