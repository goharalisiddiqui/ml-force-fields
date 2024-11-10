#!/mnt/projects/sne_students/B2024-GS-Anis-MLFFs_for_MOF_Applications/.venv/bin/python
from ase.io import read
from ase.io.lammpsdata import write_lammps_data
import argparse

if __name__ == '__main__':

    parser = argparse.ArgumentParser(prog="LAMMPSinput",description='Create LAMMPS input file for Pd_Cage')
    parser.add_argument('-d', "--dir",dest="directory",help="Directory containing the structure file")
    args = parser.parse_args()
    directory = args.directory
    
    structure = read(f"{directory}/structure.xyz")
    write_lammps_data(f"{directory}/data.lammps",structure,atom_style="atomic",units="metal",specorder=["H","C","Pd","N"])
    
    