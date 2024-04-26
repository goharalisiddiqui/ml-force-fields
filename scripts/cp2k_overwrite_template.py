#!/mnt/projects/sne_students/I2024-GS-Steffen-MLFF/.venv/bin/python

# open the UiO66.inp file in the directory that was passed as -d flag

import argparse
import re
from ase.io import read
import os

parser = argparse.ArgumentParser(
    prog="CP2KTemplate",
    description="Setup the CP2K input files for the initial configurations.",
)
parser.add_argument(
    "-d",
    "--directory",
    dest="iteration_directory",
    help="Defines the directory where the initial configurations are stored.",
)

parser.add_argument(
    "-n",
    "--number",
    dest="number_of_samples",
    help = "Defines how many initial walkers are setup.",
    type=int,
    default=50,
)
args = parser.parse_args()
no_of_initial_samples = args.number_of_samples

for walker_directory in range(no_of_initial_samples):
    with open("input/Pd_cage.inp", "r") as input_file:
        data = input_file.read()
        structure = read(f"runs/{args.iteration_directory}/{walker_directory}/structure.xyz")
        lattice_vectors = structure.get_cell()
        lattice_vectors = lattice_vectors.tolist()
        # inplace replace the template with the actual structure
        data = re.sub(
            r"STRUCTURE_FILE",
            f"runs/{args.iteration_directory}/{walker_directory}/structure.xyz",
            data,
        )
        data = re.sub(r"X_LATTICE_VECTOR", f"{lattice_vectors[0][0]} 0.0 0.0", data)
        data = re.sub(r"Y_LATTICE_VECTOR", f"0.0 {lattice_vectors[1][1]} 0.0", data)
        data = re.sub(r"Z_LATTICE_VECTOR", f"0.0 0.0 {lattice_vectors[2][2]}", data)
        #
        with open(
            f"runs/{args.iteration_directory}/{walker_directory}/Pd_cage.inp", "w"
        ) as output_file:
            output_file.write(data)
