#!/mnt/projects/sne_students/B2024-GS-Anis-MLFFs_for_MOF_Applications/.venv/bin/python
import numpy as np
import pandas as pd
import argparse
from ase import Atoms, io
from numpy import array

parser = argparse.ArgumentParser(
        description="Extract a frame from lammps.traj file"
    )
parser.add_argument("-f", "--frame", dest="frame", required=True) # Timestep
parser.add_argument("-o", "--output", dest="output", required=True) # Path to store it
parser.add_argument("-i", "--input", dest="input") # Path of the lammps.traj file

timestep = parser.parse_args().frame
path_output = parser.parse_args().output
input_file = parser.parse_args().input

with open(f"{input_file}") as t_f:
        lines = t_f.readlines()
        for i in range(len(lines)):
            # Find the timestep
            if lines[i].strip() == "ITEM: TIMESTEP" and lines[i+1].strip() == str(timestep):
                # The positions are stored in 134 lines (number of atoms)
                positions = lines[i + 9 : i + 143]  
                break
        # Extract the data (relative position w.r.t to the box)
        atomic_positions = np.genfromtxt(positions, dtype=float)
        atomic_positions = pd.DataFrame(atomic_positions).set_index(0).sort_index()
        chemical_symbols = {1: "H", 2: "C", 3: "Pd", 4: "N"}
        atomic_positions[1] = atomic_positions[1].map(chemical_symbols)
        # Calculate the absolute positions
        atomic_positions[2] = (atomic_positions[2] * 36) % 36
        atomic_positions[3] = (atomic_positions[3] * 36) % 36
        atomic_positions[4] = (atomic_positions[4] * 36) % 36

        unit_cell = array([[36.0, 0.0, 0.0], [0.0, 36.0, 0.0], [0.0, 0.0, 36.0]])

        # Create structure
        structure = Atoms(
            symbols=atomic_positions[1],
            positions=atomic_positions[[2, 3, 4]].values,
            cell=unit_cell,
            pbc=[False, False, False],
        )

        # Write the structure file
        io.write(path_output, structure)