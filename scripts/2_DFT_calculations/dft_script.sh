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
initial_structure=""
threshold=1e-06
run_name="untitled"
system_name="Pd-cage"
walkers=50
while getopts ":i:p:r:n:s:f:" opt; do
  case $opt in
    i) iteration="$OPTARG"
    ;;
    p) threshold="$OPTARG"
    ;;
    r) run_name="$OPTARG"
    ;;
    n) walkers="$OPTARG"
    ;;
    s) system_name="$OPTARG"
    ;;
    f) initial_structure="$OPTARG"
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
echo "System name: $system_name"
echo "Number of walkers: $walkers"
echo "Initial structure: $initial_structure"
echo $banner

# Check if the run directory exists and create it if it doesn't
if [ ! -d "runs"/$run_name ]; then
    echo "Directory $run_name does not exist"
    if [ "$iteration" -eq 0 ]; then
        echo "Creating run directoy $run_name ..."
        exit 1
    else
        echo "Quiting..."
        exit 1
    fi
else
    echo "Directory $run_name exists"
    echo "Looking for relaxation results..."
    if [ ! -d "runs"/$run_name/relaxation ]; then
        if [ -z "$initial_structure" ]; then
            echo "Relaxation directory runs/$run_name/relaxation not found. Please relax the structure first. You can override this by providing the initial structure with the -f flag. Quiting..."
            exit 1
        else
            echo "Relaxation directory runs/$run_name/relaxation not found"
            echo "Using provided initial structure $initial_structure ..."
        fi
    else
        echo "Relaxation directory found"
        echo "Checking if relaxation is complete..."
        if [ -f "runs"/$run_name/relaxation/relaxed_structure.xyz ]; then
            echo "Relaxation is complete"
            echo "Using relaxed structure runs/$run_name/relaxation/relaxed_structure.xyz as initial structure..."
            initial_structure="runs/$run_name/relaxation/relaxed_structure.xyz"
        else
            echo "Relaxation is not complete. Quiting..."
            exit 1
        fi
    fi
fi




    echo "Looking for relaxation results..."

else
    echo "Creating run directoy $run_name ..."
    mkdir -p runs/$run_name
fi

run_directory="runs/$run_name/$iteration/dft"
mkdir -p $run_directory
if [ "$iteration" -eq 0 ]; then
    echo "Creating initial directories for iteration $iteration ..."
    # Create the initial samples
    scripts/2_DFT_calculations/cp2k_sample_initial_config.py -r $run_directory -n $walkers -i $initial_structure
else
    previous_iteration=$((iteration-1))
    md_run_directory="runs/$run_name/$previous_iteration/md"
    it=0
    while [ -d $md_run_directory/$it ]; do
        mkdir -p $run_directory/$it
        cp -r $md_run_directory/$it/fail_frame.xyz $run_directory/$it/structure.xyz
        it=$((it+1))
    done
    echo "Created folders and copied failed frames from md_run_directory ..."
    mlff_run_directory="runs/$run_name/$iteration/mlff"
    mkdir -p $mlff_run_directory
    cp runs/$run_name/$previous_iteration/mlff/train.xyz $mlff_run_directory/train.xyz
    cp runs/$run_name/$previous_iteration/mlff/validate.xyz $mlff_run_directory/validate.xyz
    echo "Copied train and validate files from runs/$run_name/$previous_iteration/mlff ..."
fi

# Create input file
echo "Creating input file for iteration $iteration ..."
python scripts/2_DFT_calculations/cp2k_input.py -r $run_directory -n "$iteration" -c "$threshold"

# Run the calculations in parallel
job_ids=()
it=0
echo "Running DFT calculations for iteration $iteration ..."
while [ -d $run_directory/$it ]; do
    job_id=$(sbatch --output $run_directory/$it/run.log scripts/2_DFT_calculations/dft.sh $run_directory/$it | awk '{print $NF}')
    job_ids+=($job_id)
    it=$((it+1))
done
waitforjobarray "${job_ids[@]}"

# Extract data from the output file
echo "Analyzing output of iteration $iteration ..."
scripts/2_DFT_calculations/extract_data.py -i runs/$run_name/$iteration
