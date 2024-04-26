#!/bin/bash

#SBATCH --partition=zencloud
#SBATCH --nodes=1
#SBATCH --ntasks-per-node=2
#SBATCH --cpus-per-task=8
#SBATCH --mem=30G             # Memory limit. [1-999][K|M|G|T]
#SBATCH --time=15:00:00          # Time limit. [[days-]hh:]mm[:ss]

#SBATCH --output=logs/log.log
rm logs/log.log

### configure email notifications
### mail types: BEGIN,END,FAIL,TIME_LIMIT,TIME_LIMIT_90,TIME_LIMIT_80

### give your job a name (and maybe a comment) to find it in the queue
#SBATCH --job-name=DFT_0
#SBATCH --comment="Initial DFT - Training ML FF"


export n_s=1
### load environment modules
module load cp2k/9.1
#Create initial structures
scripts/cp2k_sample_initial_config.py -n $n_s
#list subdirs
scripts/cp2k_overwrite_template.py -d 0 -n $n_s
for dir in $(seq 0 $((n_s-1)))
do
    simulation_dir=runs/0/$dir
    #1 sim, 1 task 2 or 4 cpus, no hyperthreading
    srun --nodes=1 --ntasks=1 --cpus-per-task=8 --mem=30G cp2k.popt -o $simulation_dir/output.out -in $simulation_dir/Pd_cage.inp &
    echo Started DFT calcuation at $simulation_dir

done
wait
# cp2k_output_analysis.py -i 0
