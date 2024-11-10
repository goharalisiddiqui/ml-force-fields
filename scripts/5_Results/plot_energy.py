import matplotlib.pyplot as plt
from pymatgen.io.cp2k.outputs import Cp2kOutput
import argparse


def extract_energy(iteration_directory):
    subdirectories = []
    total_energies = []

    for i in range(50):
        subdirectories.append(str(i))

    #Go through all the simulations
    for subdirectory in subdirectories:
        #Construct the paths for each simulation
        path_subdirectory = iteration_directory + subdirectory
        path_output = path_subdirectory + "/output.out"

        try:
            #Parse the output
            dft_output = Cp2kOutput(path_output)
            dft_output.ran_successfully()
            dft_output.convergence()

            #Check if the simulation completed successfully
            if dft_output.completed and dft_output.data["scf_converged"][0]:
                dft_output.parse_energies()

                #Extract the final energy value and add it to the list
                total_energy = dft_output.final_energy
                total_energies.append(total_energy)
            else:
                print(f"Simulation {subdirectory} did not converge")
                return
        
        except:
            print(f"Error in {path_subdirectory}")
            return
        
    return total_energies


def plot_energy(iteration_directory, initial_energy, iteration_number, total_energies):        
    indices_directories = list(range(0, 50))

    #Construct the graph
    plt.figure(figsize=(10, 6))
    plt.plot(indices_directories, total_energies, marker='*', label='Total Energy', color='blue')

    #Add the total energy of the initial structure
    plt.axhline(y=initial_energy, color='red', linestyle='--', label=f"Initial Energy ({initial_energy} eV)")

    #Add a label, title, grid and legend
    plt.ylabel('Total Energy [eV]')
    plt.xlabel('Simulation Index')
    plt.title(f'Total Energies of the last frames of iteration {iteration_number}')
    plt.grid(True)
    plt.legend()

    #Save it in the iteration directory
    plt.savefig(iteration_directory + "energy_last_frame.png")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Plot the total energy of the last snapshot of the MD simulation")
    parser.add_argument('iteration_directory', type=str, help="Path of the iteration directory")
    parser.add_argument('iteration_number', type=int)

    #Total energy of the initial configuration
    energy_initial = -22631

    args = parser.parse_args()
    total_energies = extract_energy(args.iteration_directory)
    plot_energy(args.iteration_directory, energy_initial, args.iteration_number, total_energies)
