#! \bin\bash

#############################################
# Utility functions
#############################################
waitforjob() {
    echo -n "Waiting for slurm job $1"
    status=$(scontrol show job $1 | grep JobState | tr '=' ' ' | awk '{print $2}')
    while [[ "$status" == "RUNNING" || "$status" == "PENDING" || "$status" == "COMPLETING" ]]
    do
        echo -n "."
        sleep 5
        status=$(scontrol show job $1 | grep JobState | tr '=' ' ' | awk '{print $2}')
    done
    if [[ "$status" == "COMPLETED" ]]; then
        echo "Job $1 completed"
    else
        echo "Job $1 failed. Status=$status ..... Quiting"
        exit
    fi
}

waitforjobarray() {
    job_ids=("$@")
    echo "Waiting for slurm jobs ${job_ids[@]}"
    failed=false
    completed=false
    while [ "$completed" = false ] && [ "$failed" = false ];
    do
        completed=true
        for job_id in "${job_ids[@]}"; do
            status=$(scontrol show job $job_id | grep JobState | tr '=' ' ' | awk '{print $2}')
            if [[ "$status" == "FAILED" || "$status" == "TIMEOUT" ]]; then
                completed=false
                failed=true
                break
            elif [[ "$status" != "COMPLETED" ]]; then
                completed=false
            fi
        done
        echo -n "."
        sleep 5
    done
    echo ""
    if [[ "$completed" = true ]]; then
        echo "Job completed"
    else
        echo "Job $job_id failed. Status=$status ..... Quiting"
        exit
    fi
}

#############################################

banner="====================================================="

run_name="untitled"
system_name="Pd-cage"
iteration=""
walkers=3
metad="False"
while getopts ":r:i:s:n:m" opt; do
  case $opt in
    r) run_name="$OPTARG"
    ;;
    i) iteration="$OPTARG"
    ;;
    s) system_name="$OPTARG"
    ;;
    n) walkers="$OPTARG"
    ;;
    m) metad="True"
    ;;
    \?) echo "Invalid option -$OPTARG" >&2
    exit 1
    ;;
  esac

  case $OPTARG in
    -*) echo "Option $opt needs a valid argument"
    exit 1
    ;;
  esac
done

if [ -z "$iteration" ]; then
  echo "Iteration number is required"
  exit 1
fi

echo $banner
echo "Started script 4_MD/md_script.sh with;"
echo "Run name: $run_name"
echo "Iteration: $iteration"
echo "System name: $system_name"
echo "Number of walkers: $walkers"
echo "Metadynamics: $metad"
echo $banner

module load python/3.9-torch1.11-cuda

iteration_directory="runs/$run_name/$iteration"
run_directory="runs/$run_name/$iteration/md"
mlff_file="$iteration_directory/mlff/mlff_${system_name}_deployed.pth"

if [ ! -d $iteration_directory ]; then
    echo "Iteration directory $iteration_directory does not exist. Quiting..."
    exit 1
elif [ ! -f $mlff_file ]; then
    echo "Trained MLFF model $mlff_file not found. Quiting..."
    exit 1
fi

mkdir -p $run_directory

# Run the calculations in parallel
job_ids=()
colvar_files=()
echo "Running MD calculations for iteration $iteration ..."
for i in $(seq 1 $walkers); do
    it=$((i-1))
    seed=$((it + 1))
    walker_directory="$run_directory/$it"
    mkdir -p $walker_directory
    if [ "$metad" = "True" ]; then
        cp input/plumed_active.dat $walker_directory/plumed.dat
    else
        cp input/plumed_passive.dat $walker_directory/plumed.dat
    fi
    scripts/4_MD/lammps_input.py -d $walker_directory -s input/initial_structure.xyz
    sed -i "s@REFDIR@${walker_directory}@g" "$walker_directory/plumed.dat"
    log_file="logs/${system_name}_md_${it}.log"
    rm -f $log_file
    rm -f $walker_directory/COLVAR
    job_id=$(sbatch --output $walker_directory/run.log scripts/4_MD/md.sh $walker_directory $mlff_file $seed | awk '{print $NF}')
    sim_dirs+=("$walker_directory")
    job_ids+=($job_id)
done

job_ids_all=("${job_ids[@]}")



# Monitor the jobs
# This monitors all the started jobs and cancels the jobs for which the script scripts/4_MD/threshold_check.py returns True
# This is very crude. Will replace it with a pyhton script later.
echo "Monitoring jobs ${job_ids[@]} ..."
completed=false
marks=( '/' '-' '\' '|' )
cancel_threshold=2.0
while [ "$completed" == false ]; do
    printf '%s\r' "${marks[i++ % ${#marks[@]}]}"
    running_jobs=()
    for job_id in "${job_ids[@]}"; do
        # echo "Checking job $job_id ..."
        status=$(scontrol show job $job_id | grep JobState | tr '=' ' ' | awk '{print $2}')
        # echo "Status=$status"
        if  [[ "$status" == "FAILED" || "$status" == "TIMEOUT" || "$status" == "CANCELLED" ]]; then
            sim_dir=""
            j=0
            for job in "${job_ids_all[@]}"; do
                # echo "Checking job $job with $job_id..."
                if [ "$job" == "$job_id" ]; then
                    sim_dir="${sim_dirs[$j]}"
                    break
                fi
                j=$((j+1))
            done
            echo "Job $job_id in $sim_dir failed. Status=$status ..."
        elif [[ "$status" == "COMPLETED" ]]; then
            echo "Job $job_id completed."
        else
            sim_dir=""
            j=0
            for job in "${job_ids_all[@]}"; do
                # echo "Checking job $job with $job_id..."
                if [ "$job" == "$job_id" ]; then
                    sim_dir="${sim_dirs[$j]}"
                    break
                fi
                j=$((j+1))
            done
            if [ "$sim_dir" == "" ]; then
                echo "Error: Simulation dir not found for job $job_id"
                exit 1
            fi
            threshold_check=$(python scripts/4_MD/threshold_check.py --dir $sim_dir)
            # echo "Threshold check for job $job_id: $threshold_check"
            if [ "$threshold_check" == "True" ]; then
                echo "Threshold reached for Job $job_id in $simdir Will cancel the job."
                scancel $job_id
            else
                running_jobs+=($job_id)
            fi
        fi
    done
    job_ids=("${running_jobs[@]}")
    # echo "Remaining jobs: ${job_ids[@]}"
    if [ ${#job_ids[@]} -eq 0 ]; then
        completed=true
    fi
    sleep 1
done
