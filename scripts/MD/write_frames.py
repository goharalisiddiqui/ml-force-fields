import argparse
import os

def last_frame1(directory_path, number):
    array_indices = []
    # Last timestep in COLVAR file
    last = 0
    for i in range(50):
        colvar_file = open(f"{directory_path}/{i}/COLVAR","r")
        j = 0
        for line in colvar_file:
            # Ignore the data of the previous simulations
            if (j < number):
                if (line.startswith("#")):
                    j += 1
                    continue
                else:
                    continue
            else:
                if (line == ""):
                    break
                else:
                    values = line.split()
                    # Handling the unit conversion : 5 fs -> 10 timesteps
                    last = float(values[0]) * 2
        array_indices.append(last)
    return array_indices

def last_frame2(rmsd_threshold, directory_path, number):
    array_indices = []
    for i in range(50):
        colvar_file = open(f"{directory_path}/{i}/COLVAR","r")
        # found variable used to handle the case where the collective variable never reaches the threshold
        found = False
        j = 0
        for line in colvar_file:
            # Ignore the data of the previous simulations
            if (j < number):
                if (line.startswith("#")):
                    j += 1
                else:
                    continue
            else:
                    values = line.split()
                    if float(values[1]) > rmsd_threshold:
                        # If the threshold is reached, take the previous timestep
                        array_indices.append((float(values[0]) - 5)* 2)
                        found = True
                        break
        if (not found):
                array_indices.append(float(values[0])* 2)
    return array_indices

def last_frame3(rmsd_threshold, directory_path, number):
    array_indices = []
    # Last timestep before the difference exceeds the threshold
    last = 0
    for i in range(50):
        colvar_file = open(f"{directory_path}/{i}/COLVAR","r")
        # found variable used to handle the case where the difference of the collective variable of two consecutive frames never reaches the threshold
        found = False
        j = 0
        for line in colvar_file:
            if (j < number):
                if (line.startswith("#")):
                    j += 1
                else:
                    continue
            else:
                    values = line.split()
                    if (float(values[1]) - last) > rmsd_threshold:
                        # If the difference exceeds the threshold, take the previous timestep
                        array_indices.append((float(values[0]) - 5)* 2)
                        found = True
                        break
                    last = float(values[1])
        if (not found):
                array_indices.append(float(values[0])* 2)
    return array_indices

def main():
    parser = argparse.ArgumentParser(
        description="Write structure files of the frames extracted from the simulation"
    )
    parser.add_argument(
        "-i",
        dest="directory",
        help="Defines the directory where simulations are stored",
        required=True,
    )
    # Method 1 : take the last snapshot of the simulation
    # Method 2 : define an RMSD cutoff
    # Method 3 : select the first snapshot in which the RMSD between two consecutive frames exceeds a specified threshold.
    parser.add_argument(
        "-m",
        dest="method",
        type = int,
        help="Defines the method used for choosing the frame",
        required=True,
    )
    # When using RESTART, the data of the previous iterations are stored in the same COLVAR file
    # number specifies the total number of iterations stored (1 by default if RESTART is not used)
    parser.add_argument(
        "-n",
        dest="number",
        type = int,
        default=1
    )
    # Define the value of the threshold
    parser.add_argument(
        "-t",
        dest="threshold",
        type = float,
        default=0.5
    )

    directory_path = parser.parse_args().directory
    method = parser.parse_args().method
    number = parser.parse_args().number
    threshold = parser.parse_args().threshold

    # Array to store the timestep at which the frames are extracted
    array_indices = []

    if method == 1:
        array_indices = last_frame1(directory_path, number)
    if method == 2:
        array_indices = last_frame2(threshold, directory_path, number)
    if method == 3:
        array_indices = last_frame3(threshold, directory_path, number)
    
    # Write the structure files of the frames extracted
    for i in range(50):
        simulation_directory = f"{directory_path}/{i}"
        os.system(f"python scripts/MD/extract_frame.py -i {simulation_directory}/lammps.traj -o {simulation_directory}/structure.xyz -f {int(array_indices[i])}")

if __name__ == "__main__":
    main()