#!/mnt/projects/sne_students/B2024-GS-Anis-MLFFs_for_MOF_Applications/.venv/bin/python
from copy import deepcopy
from ase.io import read, write
import os
import numpy as np


def create_initial_sample():
        new_structure = deepcopy(structure)
        new_structure.set_positions(initial_positions + np.random.uniform(-0.08,0.08,initial_positions.shape))
        return new_structure

if __name__ == "__main__":
   
    structure = read(f"input/initial_structure.xyz")
    # Extract the positions
    initial_positions = structure.get_positions()

    np.random.seed(0)

    for i in range(50):
        # Add random noise
        new_structure = create_initial_sample()
        os.makedirs(f"runs/0/{i}",exist_ok=True)
        write(f"runs/0/{i}/structure.xyz",new_structure)

