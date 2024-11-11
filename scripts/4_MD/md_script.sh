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
while getopts ":r:i:s:n:" opt; do
  case $opt in
    r) run_name="$OPTARG"
    ;;
    i) iteration="$OPTARG"
    ;;
    s) system_name="$OPTARG"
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

if [ -z "$iteration" ]; then
  echo "Iteration number is required"
  exit 1
fi

echo $banner
echo "Started script 4_MDD/md_script.sh with;"
echo "Run name: $run_name"
echo "Iteration: $iteration"
echo "System name: $system_name"
echo "Number of walkers: $walkers"
echo $banner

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
echo "Running MD calculations for iteration $iteration ..."
for i in $(seq 1 $walkers); do
    it=$((i-1))
    seed=$((it + 1))
    walker_directory="$run_directory/$it"
    mkdir -p $walker_directory
    cp input/plumed_input.dat $walker_directory/plumed.dat
    scripts/4_MD/lammps_write_data_input.py -d $walker_directory -s input/initial_structure.xyz
    sed -i "s@REFDIR@${walker_directory}@g" "$walker_directory/plumed.dat"
    job_id=$(sbatch --output logs/${system_name}_md_${it}.log scripts/4_MD/md.sh $walker_directory $mlff_file $seed | awk '{print $NF}')
    job_ids+=($job_id)
done
waitforjobarray "${job_ids[@]}"
