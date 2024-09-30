import argparse
import numpy as np
import matplotlib.pyplot as plt

def collect_rmsd_data(iteration, number):
    rmsd_data = [] 
    # Used to set the limits in the diagram
    largest_timestep = 0
    largest_rmsd = 0

    for i in range(50):  
        with open(f"{iteration}/{i}/COLVAR") as colvar_file:
            timestep_array = []
            rmsd_array = []
            j = 0
            for line in colvar_file:
                # Ignore the data of the previous simulations
                if j < number:
                    if line.startswith("#"):
                        j += 1
                    else:
                        continue
                else:
                    values = line.split()
                    # Handling the unit conversion
                    timestep = float(values[0]) * 2  
                    rmsd_value = float(values[1])  
                    timestep_array.append(timestep)
                    rmsd_array.append(rmsd_value)
                    # If a new high value is reached, update the limits
                    if (timestep > largest_timestep):
                        largest_timestep = timestep
                    if (rmsd_value > largest_rmsd):
                        largest_rmsd = rmsd_value

        rmsd_data.append((np.array(timestep_array), np.array(rmsd_array)))

    return rmsd_data, largest_rmsd, largest_timestep

def rmsd_diagram(iteration, rmsd_data, largest_rmsd, largest_timestep):
    diagram, axes = plt.subplots(figsize=(10, 5))

    for i in range(50):
        timesteps = rmsd_data[i][0]  # Array of timesteps of simulation i
        rmsd_values = rmsd_data[i][1]  # Array of rmsd values of simulation i
        axes.plot(timesteps, rmsd_values, alpha=0.2, color="black")  

    # Limits of the axes
    axes.set_xlim(0, largest_timestep)
    axes.set_ylim(0, largest_rmsd)

    # Labes, titles
    axes.set_ylabel("RMSD [A]")
    axes.set_xlabel("Timestep")
    diagram.suptitle(f"RMSD Data from Iteration {iteration}")

    # Store the diagram in the directory
    diagram.savefig(f"{iteration}/rmsd_data.png")

def main():
    parser = argparse.ArgumentParser(
        description="Create a diagram for RMSD values"
    )
    parser.add_argument(
        "-i",
        dest="directory",
        help="Defines the directory where simulations are stored",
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

    directory_path = parser.parse_args().directory
    number = parser.parse_args().number

    # Collect the data
    rmsd_data, largest_rmsd, largest_timestep = collect_rmsd_data(directory_path, number)
    # Create the diagram
    rmsd_diagram(directory_path, rmsd_data, largest_rmsd, largest_timestep)

if __name__ == "__main__":
    main()