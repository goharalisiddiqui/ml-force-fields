import matplotlib.pyplot as plt
import argparse
from plot_energy import extract_energy

def plot_energy_compare(total_energies_list, energy_initial, iteration_indices):
    indices_directories = list(range(0, 50))

    #Construct the graph
    plt.figure(figsize=(10, 6))

    #Go through all the list
    for index, total_energies in enumerate(total_energies_list):
        plt.plot(indices_directories, total_energies, marker='*', label=f'Total energies from iteration {iteration_indices[index]}')

    #Add the total energy of the initial structure
    plt.axhline(y=energy_initial, color='red', linestyle='--', label=f"Initial Energy ({energy_initial} eV)")

    #Add a label, title, grid, and legend
    plt.ylabel('Total Energy [eV]')
    plt.xlabel('Simulation Index')
    plt.title('Total Energies of the last frames from Multiple Iterations')
    plt.grid(True)
    plt.legend()

    #Save the graph
    plt.savefig("runs/energy_compare.png")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Plot the total energies of the last frames of multiple iterations")
    parser.add_argument('iteration_indices', type=int, nargs='+', help="Indices of the iterations to compare")

    args = parser.parse_args()
    iteration_indices = args.iteration_indices
    total_energies_list = []
    for iteration_index in iteration_indices:
        #Create the path for the iteration directory
        iteration_directory = f"runs/{iteration_index}/"
        total_energies_list.append(extract_energy(iteration_directory))
    
    #Total energy of the initial configuration
    energy_initial = -22631

    plot_energy_compare(total_energies_list, energy_initial, iteration_indices)
