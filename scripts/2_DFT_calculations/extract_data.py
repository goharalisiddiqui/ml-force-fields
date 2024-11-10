#!/mnt/projects/sne_students/B2024-GS-Anis-MLFFs_for_MOF_Applications/.venv/bin/python
import argparse
from pymatgen.io.cp2k.outputs import Cp2kOutput
from ase import Atoms,io
from numpy import array,squeeze

def write_structure_file(directory_path):
    output_path = f"{directory_path}/output.out"
    # Parse the output file
    output = Cp2kOutput(output_path)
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

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description='Extract data from CP2K output files and write them in XYZ format')
    # When dealing with DFT calculations inside the iterations (Path)
    parser.add_argument('-i', dest="iteration_directory")
    # When dealing with DFT calculations of initial or distorted configurations (Path)
    parser.add_argument('-p', dest="dft_directory")
    # Number of walkers
    parser.add_argument('-w', dest="n_walkers", type=int, required=True)

    args = parser.parse_args()

    iteration_directory = args.iteration_directory
    dft_directory = args.dft_directory
    walkers = args.n_walkers

    if dft_directory is not None:
        write_structure_file(dft_directory)
    else:
        train_dataset = open(f"{iteration_directory}/train.xyz", "a")
        validate_dataset = open(f"{iteration_directory}/validate.xyz", "a")
        for i in range(walkers):
            # Path of the directory of every MD simulation
            directory_path = f"{iteration_directory}/{i}"
            write_structure_file(directory_path)
            with open(f"{directory_path}/structure.xyz", 'r') as structure_file:
                # Split to training and validation
                if i < 45:
                    train_dataset.write(structure_file.read())
                else:
                    validate_dataset.write(structure_file.read())
        train_dataset.close()
        validate_dataset.close()