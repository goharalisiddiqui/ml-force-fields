#!/mnt/projects/sne_students/B2024-GS-Anis-MLFFs_for_MOF_Applications/.venv/bin/python
from copy import deepcopy
from ase.io import read, write
import os
import numpy as np
import argparse


def create_initial_sample():
        new_structure = deepcopy(structure)
        new_structure.set_positions(initial_positions + np.random.uniform(-0.08,0.08,initial_positions.shape))
        return new_structure

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description='Create initial DFT structures')
    # Run name
    parser.add_argument('-r', dest="run_directory", required=True)
    # Number of walkers
    parser.add_argument('-n', dest="n_walkers", type=int, required=True)
    # Initial Structure
    parser.add_argument('-i', dest="initial_structure", type=str, required=True)

    args = parser.parse_args()

    run_directory = args.run_directory
    walkers = args.n_walkers

    structure = read(args.initial_structure)
    # Extract the positions
    initial_positions = structure.get_positions()

    np.random.seed(0)

    if not os.path.exists(run_directory):
        raise FileNotFoundError(f"CP2K_INIT_SAMPLING: {run_directory} does not exist")

    for i in range(walkers):
        # Add random noise
        new_structure = create_initial_sample()
        os.makedirs(f"{run_directory}/{i}",exist_ok=True)
        write(f"{run_directory}/{i}/structure.xyz",new_structure)

