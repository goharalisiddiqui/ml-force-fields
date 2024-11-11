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

iteration=0
initial_structure="input/initial_structure.xyz"
threshold=1e-06
run_name="untitled"
walkers=3
while getopts ":i:p:r:n:" opt; do
  case $opt in
    a) iteration="$OPTARG"
    ;;
    p) threshold="$OPTARG"
    ;;
    r) run_name="$OPTARG"
    ;;
    n) walkers="$OPTARG"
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

echo $banner
echo "Started script 2_DFT_calculations/dft_script.sh with;"
echo "Iteration: $iteration"
echo "Threshold: $threshold"
echo "Run name: $run_name"
echo $banner

# Check if the run directory exists and create it if it doesn't
if [ -d "runs"/$run_name ]; then
    echo "Directory $run_name exists"
    echo "Looking for relaxation results..."
    if [ -d "runs"/$run_name/relaxation ]; then
        echo "Relaxation directory found"
        echo "Checking if relaxation is complete..."
        if [ -f "runs"/$run_name/relaxation/relaxed_structure.xyz ]; then
            echo "Relaxation is complete"
            echo "Using relaxed structure runs/$run_name/relaxation/relaxed_structure.xyz as initial structure instead of $initial_structure..."
            initial_structure="runs/$run_name/relaxation/relaxed_structure.xyz"
        else
            echo "Relaxation is not complete. Quiting..."
            exit 1
        fi
    else
        echo "Relaxation directory not found. Quiting..."
        exit 1
    fi
else
    echo "Creating run directoy $run_name ..."
    mkdir -p runs/$run_name
fi

run_directory="runs/$run_name/$iteration/dft"
if [ "$iteration" -eq 0 ]; then
    echo "Creating initial directories for iteration $iteration ..."
    # Create the directory
    mkdir -p $run_directory
    # Create the initial samples
    scripts/2_DFT_calculations/cp2k_sample_initial_config.py -r $run_directory -n $walkers -i $initial_structure
fi


# Create input file
echo "Creating input file for iteration $iteration ..."
python scripts/2_DFT_calculations/cp2k_input.py -r $run_directory -n "$iteration" -c "$threshold" -w "$walkers"

# Run the calculations in parallel
job_ids=()
echo "Running DFT calculations for iteration $iteration ..."
for i in $(seq 1 $walkers); do
    it=$((i-1))
    job_id=$(sbatch scripts/2_DFT_calculations/dft.sh $run_directory/$it | awk '{print $NF}')
    job_ids+=($job_id)
done
waitforjobarray "${job_ids[@]}"

# Extract data from the output file
echo "Analyzing output of iteration $iteration ..."
scripts/2_DFT_calculations/extract_data.py -i $run_directory -w $walkers
