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
while getopts ":r:" opt; do
  case $opt in
    r) run_name="$OPTARG"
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

if [ "$run_name" == "untitled" ]; then
    echo "Please provide a run name using -r option"
    exit 1
fi

echo $banner
echo "Initial Relaxation of structure;"
echo "Run name: $run_name"
echo $banner

# Check if the run directory exists and create it if it doesn't
if [ -d "runs"/$run_name ]; then
    echo "Directory $run_name exists. Please provide a different name"
    exit 1
else
    echo "Creating run directoy $run_name ..."
    mkdir -p runs/$run_name/relaxation
fi


# Create input file
echo "Copying input file for relaxation ..."
cp input/initial_structure.xyz input/Pd_cage_relax.inp runs/$run_name/relaxation/

# Run the calculations in parallel
echo "Starting relaxation ..."
jobid=$(sbatch --job-name=Cp2k_relax scripts/1_relaxation_convergence/relax.sh runs/$run_name/relaxation | awk '{print $NF}')
echo "Relaxation started with Job id: $jobid"