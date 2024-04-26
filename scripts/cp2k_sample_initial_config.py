#!/mnt/projects/sne_students/I2024-GS-Steffen-MLFF/.venv/bin/python

#load the intial strucutre file in ase
from copy import deepcopy
from ase.io import read, write
import os
import argparse
import numpy as np


if __name__ == "__main__":
    parser = argparse.ArgumentParser(prog="InitSample",description='Setup the randomly sampled initial configurations.')
    parser.add_argument('-n', "--number",dest="number_of_samples",help="Defines how many initial walkers are setup.",type=int,default=50)
    args = parser.parse_args()
    no_of_initial_samples = args.number_of_samples

    #check if subdir "0" exists, if not create it
    if not os.path.exists("runs/0"):
        os.mkdir("runs/0")

    structure = read(f"input/initial_structure.xyz")

    #add small random noise to the position of the atoms

    np.random.seed(0)

    initial_positions = structure.get_positions()

    def create_initial_sample():
        new_structure = deepcopy(structure)
        new_structure.set_positions(initial_positions + np.random.uniform(-0.08,0.08,initial_positions.shape))

        return new_structure

    for i in range(no_of_initial_samples):
        new_structure = create_initial_sample()
        os.makedirs(f"runs/0/{i}",exist_ok=True)
        write(f"runs/0/{i}/structure.xyz",new_structure)

