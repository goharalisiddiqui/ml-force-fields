#!/bin/bash
#SBATCH -J Cp2k
### number of cores
#SBATCH -c 8
#SBATCH -n 8
#SBATCH -N 1
#SBATCH -p zencloud
#SBATCH --mem=120GB
#SBATCH --gpus=0
#SBATCH --time=100:00:00
#SBATCH --export=ALL
#SBATCH -o /home/ge45daw/slurm_logs/slurm-%J.out
#SBATCH -e /home/ge45daw/slurm_logs/slurm-%J.err

####### CLEANING THE ENV #######
module purge
# spack env deactivate
# spack unload --all
################################

####### LOADING REQUIRED MODULES #######
if [ "$SLURM_JOB_PARTITION" == "gpucloud" ] ; then
    ## GPUCLOUD
    # watch -n 1 "nvidia-smi -q -d UTILIZATION >> /home/ge45daw/slurm_logs/slurm-$SLURM_JOB_ID.gpu" &> /dev/null &
    module load spack_x86_64_v3
    module load cp2k/9.1
elif [ "$SLURM_JOB_PARTITION" == "wom" ] ; then
    ## WOM
    # watch -n 1 "nvidia-smi -q -d UTILIZATION >> /home/ge45daw/slurm_logs/slurm-$SLURM_JOB_ID.gpu" &> /dev/null &
    module load spack_x86_64_v3
    module load cp2k/9.1
elif [ "$SLURM_JOB_PARTITION" == "carlos" ] ; then
    ## CARLOS
    # watch -n 1 "nvidia-smi -q -d UTILIZATION >> /home/ge45daw/slurm_logs/slurm-$SLURM_JOB_ID.gpu" &> /dev/null &
    module load spack_x86_64_v3
    module load cp2k/9.1
elif [ "$SLURM_JOB_PARTITION" == "microcloud" ] ; then
    ## CARLOS
    module load spack_x86_64_v3
    module load cp2k/9.1
elif [ "$SLURM_JOB_PARTITION" == "zencloud" ] ; then
    ## ZENCLOUD
    module load spack_x86_64_v3
    module load cp2k/9.1
fi
#######################################

####### SETTING ENV VARIABLE #######
export OMP_NUM_THREADS=${SLURM_CPUS_PER_TASK}
####################################


(srun -n 8 -c 8 --mem 120G cp2k.psmp -o ./output.out -in ./Pdcage_aimd.inp) &



wait