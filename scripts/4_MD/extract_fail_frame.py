import os
import argparse

from ase.io import read
from ase.io.lammpsdata import write_lammps_data
from ase.io.proteindatabank import write_proteindatabank

from utils import plumed_outfile_reader
from utils import read_lammpsTraj

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Extract all the frames of the MD simulation")
    parser.add_argument('-s', dest='simulation_directory', type=str, help="Path of the simulation directory")
    parser.add_argument('--mol', required=True, dest='system_name', type=str, help="System to know the atoms indices", choices=['Pd-cage'])

    args = parser.parse_args()

    metric = "CV"
    threshold = 0.5

    simulation_directory = args.simulation_directory
    trajectory_file = f"{simulation_directory}/lammps.traj"
    colvar_file = f"{simulation_directory}/COLVAR"

    metric_values = plumed_outfile_reader(colvar_file, columns=[metric])

    if args.system_name == 'Pd-cage':
        elem_dict = {'1': 1, '2': 6, '3': 46, '4': 7} # This is specific to the Pd_Cage structure
    else:
        raise ValueError(f"LAMMPS_ANALYSE: System {args.system_name} not recognized.")

    lammps_traj = read_lammpsTraj(trajectory_file, elem_type_dict=elem_dict)

    if  len(metric_values) != len(lammps_traj):
        print(f"Number of frames in the trajectory file and the COLVAR file match for simulation {simulation_directory}. Will trim the trajectory file.")
        lammps_traj = lammps_traj[:len(metric_values)]

    fail_frame_timestamp = metric_values[metric_values[metric] > threshold]
    if len(fail_frame_timestamp) == 0:
        print(f"LAMMPS_FAIL_FRAME: No frame failed the threshold {threshold} for simulation {simulation_directory}. Taking last frame.")
        fail_frame_timestamp = metric_values.index[-1]
    else:
        fail_frame_timestamp = fail_frame_timestamp.index[0]

    fail_frame_id = metric_values.index.get_loc(fail_frame_timestamp)
    fail_frame = lammps_traj[fail_frame_id]

    fail_frame.write(f"{simulation_directory}/fail_frame.xyz")

