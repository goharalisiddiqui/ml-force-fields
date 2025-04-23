import os
import sys
import numpy as np
import pandas as pd
from mace.calculators import mace_mp
sys.path.append('/mnt/projects/sne/Gohar/5.PROJECT_ML_Potentials_for_MOFs/mlff_framework/')
from utils.io_coordinates import *
from utils.fs import *

eval_data = "eval_data.xyz"



atoms = xyz_to_ase(eval_data)
calc = mace_mp(model="medium", device='cuda')

ref_energies = []
ref_forces = []
energies = []
forces = []

for atom in atoms:
    if 'total_energy' in atom.info:
        ref_energies.append(atom.info['total_energy'])
    atom.calc = calc
    energies.append(atom.get_potential_energy())
    forces.append(atom.get_forces())
    
    atom.calc = None
    atom.info["energy"] = energies[-1]
    atom.set_array("forces", forces[-1])

energies = np.array(energies)
forces = np.array(forces).flatten()
ref_energies = np.array(ref_energies)
ref_forces = np.array(ref_forces)

with open('eval_output.xyz', 'w') as f:
    f.write(ase_to_xyz(atoms))