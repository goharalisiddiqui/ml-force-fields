#############################################

banner="====================================================="

run_name="untitled"
system_name="Pd-cage"
iteration=""
metad="False"
while getopts ":r:i:s:n:m" opt; do
  case $opt in
    r) run_name="$OPTARG"
    ;;
    i) iteration="$OPTARG"
    ;;
    s) system_name="$OPTARG"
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
echo "Started script 4_MD/postmd_script.sh with;"
echo "Run name: $run_name"
echo "Iteration: $iteration"
echo "System name: $system_name"
echo $banner

module load python/3.9-torch2-cuda12

iteration_directory="runs/$run_name/$iteration"
run_directory="runs/$run_name/$iteration/md"

if [ ! -d $iteration_directory ]; then
    echo "Iteration directory $iteration_directory does not exist. Quiting..."
    exit 1
elif [ ! -d $run_directory ]; then
    echo "Run directory $run_directory does not exist. Quiting..."
    exit 1
fi


# Creating the PDB trajectories
echo "Creating pdb files for iteration $iteration ..."
it=0
while [ -d "$run_directory/$it" ]; do
    python scripts/4_MD/create_pdb.py -s $run_directory/$it -o --mol $system_name
    it=$((it + 1))
done

# Creating the PDB trajectories
echo "Extracting fail frames for iteration $iteration ..."
it=0
while [ -d "$run_directory/$it" ]; do
    python scripts/4_MD/extract_fail_frame.py -s $run_directory/$it --mol $system_name
    it=$((it + 1))
done



