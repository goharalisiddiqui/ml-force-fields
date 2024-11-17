
import os
import argparse
from ase.io import read
from ase.io.lammpsdata import write_lammps_data
from ase.io.proteindatabank import write_proteindatabank
from utils import read_lammpsTraj

def lammpsTraj_to_pdb(ltraj_file, pdb_path=None, pdb_name='traj.pdb', elem_dict=None, overwrite=False):
    #Path of the trajectory file
    traj = read_lammpsTraj(ltraj_file, elem_dict)
    if pdb_path is None:
        pdb_path = os.path.dirname(ltraj_file)
    pdb_file = f"{pdb_path}/{pdb_name}"
    if os.path.exists(pdb_file):
        if not overwrite:
            raise FileExistsError(f"LAMMPS_ANALYSE: File {pdb_file} already exists.")
        else:
            print(f"LAMMPS_ANALYSE: Overwriting {pdb_file}")
    if not os.path.exists(pdb_path):
        os.makedirs(pdb_path)

    write_proteindatabank(pdb_file, traj)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Extract all the frames of the MD simulation")
    parser.add_argument('-s', dest='simulation_directory', type=str, help="Path of the simulation directory")
    parser.add_argument('--mol', required=True, dest='system_name', type=str, help="System to know the atoms indices", choices=['Pd-cage'])
    parser.add_argument('-o', dest='overwrite', action="store_true", help="Overwrite the file if it exists")
    args = parser.parse_args()

    simulation_directory = args.simulation_directory
    trajectory_file = f"{simulation_directory}/lammps.traj"

    if args.system_name == 'Pd-cage':
        elem_dict = {'1': 1, '2': 6, '3': 46, '4': 7} # This is specific to the Pd_Cage structure
    else:
        raise ValueError(f"LAMMPS_ANALYSE: System {args.system_name} not recognized.")

    lammpsTraj_to_pdb(trajectory_file, elem_dict=elem_dict, overwrite=args.overwrite)
