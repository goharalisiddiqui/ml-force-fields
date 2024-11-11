#!/mnt/projects/sne_students/B2024-GS-Anis-MLFFs_for_MOF_Applications/.venv/bin/python
import os,argparse
from pymatgen.io.cp2k.outputs import Cp2kOutput
from ase import Atoms,io
from numpy import array,squeeze

def write_structure_file(directory_path):
    output_path = f"{directory_path}/output.out"
    # Parse the output file
    output = Cp2kOutput(output_path)
    try:
        output.ran_successfully()
    except:
        print(f"EXTRACT_DATA: CP2K calculation in {directory_path} did not run successfully. Continuing to the next iteration.")
        return False
    output.parse_energies()
    output.parse_forces()
    # Extract the atoms and their positions
    structure = io.read(f"{directory_path}/structure.xyz")
    chemical_symbols = structure.get_chemical_symbols()
    atomic_positions = structure.get_positions()

    unit_cell = array([[36.0, 0.0, 0.0], [0.0, 36.0, 0.0], [0.0, 0.0, 36.0]])
    # Create the Atoms object
    structure = Atoms(
    cell = unit_cell,
    pbc = [False, False, False],
    symbols = chemical_symbols,
    positions = atomic_positions,
    )
    structure.info["total_energy"] = output.final_energy
    structure.set_array("forces", squeeze(output.data["forces"]))
    # Write the XYZ file
    io.write(f"{directory_path}/structure.xyz", structure)
    return True

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description='Extract data from CP2K output files and write them in XYZ format')
    # When dealing with DFT calculations inside the iterations (Path)
    parser.add_argument('-i', dest="iteration_directory")
    # When dealing with DFT calculations of initial or distorted configurations (Path)
    parser.add_argument('-p', dest="dft_directory")
    # Number of walkers
    parser.add_argument('-w', dest="n_walkers", type=int, required=True)
    # Train proportion
    parser.add_argument('-t', dest="train_prop", type=float, required=False, help="Proportion of the data to be used for training")

    args = parser.parse_args()

    iteration_directory = args.iteration_directory
    dft_directory = args.dft_directory
    walkers = args.n_walkers
    train_prop = args.train_prop

    if dft_directory is not None:
        write_structure_file(dft_directory)
    else:
        dataset = []
        for i in range(walkers):
            # Path of the directory of every MD simulation
            directory_path = f"{iteration_directory}/{i}"
            if os.path.exists(f"{directory_path}/output.out"):
                if write_structure_file(directory_path):
                    with open(f"{directory_path}/structure.xyz", 'r') as structure_file:
                        dataset.append(structure_file.read())
            else:
                print(f"EXTRACT_DATA: Output file for iteration {i} not found. Continuing to the next iteration.")
        train_prop = 0.9
        train_size = int(train_prop * len(dataset))
        val_size = len(dataset) - train_size
        print(f"EXTRACT_DATA: Extracted {len(dataset)} frames from {walkers} walkers. Splitting into {train_size} training and {val_size} validation frames.")

        with open(f"{iteration_directory}/train.xyz", "a") as train_dataset:
            for frame in dataset[:train_size]:
                train_dataset.write(frame)

        with open(f"{iteration_directory}/validate.xyz", "a") as validate_dataset:
            for frame in dataset[train_size:]:
                validate_dataset.write(frame)

        print(f"EXTRACT_DATA: Data extraction complete. Training and validation datasets written to {iteration_directory}/train.xyz and {iteration_directory}/validate.xyz respectively.")