#! .venv/bin/python
import argparse
import os
from ase.io import read
from ase.io.lammpsdata import write_lammps_data
from ase.io.proteindatabank import write_proteindatabank

if __name__ == '__main__':

    parser = argparse.ArgumentParser(prog="LAMMPSinput",description='Create LAMMPS input file for Pd_Cage')
    parser.add_argument('-d', "--dir", required=True, dest="walker_directory", help="Directory containing the structure file")
    parser.add_argument('-s', "--struct", required=True, dest="structure_file", help="Structure file for of DFT run.")
    args = parser.parse_args()
    walker_directory = args.walker_directory
    structure_file = args.structure_file

    if not os.path.exists(structure_file):
        raise FileNotFoundError(f"LAMMPS_WRITE_DATA: File {structure_file} not found.")

    structure = read(structure_file)
    write_lammps_data(f"{walker_directory}/data.lammps",structure,atom_style="atomic",units="metal",specorder=["H","C","Pd","N"])
    write_proteindatabank(f"{walker_directory}/reference_structure.pdb",structure)
