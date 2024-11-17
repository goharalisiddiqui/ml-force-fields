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
while getopts ":r:i:s:" opt; do
  case $opt in
    r) run_name="$OPTARG"
    ;;
    i) iteration="$OPTARG"
    ;;
    s) system_name="$OPTARG"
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
echo "Started script 3_Training/train_script.sh with;"
echo "Run name: $run_name"
echo "Iteration: $iteration"
echo "System name: $system_name"
echo $banner

run_directory="runs/$run_name/$iteration/mlff"

if [ ! -d $run_directory ]; then
    echo "Directory $run_directory does not exist. Quiting..."
    exit 1
elif [ ! -f $run_directory/train.xyz ]; then
    echo "Train dataset not found. Quiting..."
    exit 1
elif [ ! -f $run_directory/validate.xyz ]; then
    echo "Validation dataset not found. Quiting..."
    exit 1
fi

run_tag="$system_name-$run_name-$iteration"
# Write the configuration file
scripts/3_Training/nequip_config.py -f $run_directory -s $run_tag

# Perform the training
job_id=$(sbatch --output $run_directory/training.log scripts/3_Training/train.sh $run_directory $system_name $run_tag | awk '{print $NF}')
echo "Training Job submitted with id $job_id"
# waitforjob $job_id