#!/mnt/projects/sne_students/I2024-GS-Steffen-MLFF/.venv/bin/python
import os
from pymatgen.io.cp2k.outputs import Cp2kOutput
from numpy import squeeze
from ase.io import read, write
from ase.io.extxyz import write_xyz

import argparse


def main():
    parser = argparse.ArgumentParser(
        prog="CP2Koutput",
        description="Append all dft output files to the train and validate files",
    )
    # The structure file to add the energy to which was created previously
    parser.add_argument(
        "-i",
        "--iteration",
        dest="iteration",
        help="Directory of the dft iteration.",
        type=str,
    )
    args = parser.parse_args()
    iteration = args.iteration
    iteration_dir_str = f"{iteration}/"

    # Maybe not hardcode...
    train_validate_split = 0.9

    # get the previous train and validate datasets to append, if iteration 0 = None

    subdirs = [
        f.path
        for f in os.scandir(iteration_dir_str)
        if f.is_dir() and f.path.split("/")[-1].isdigit()
    ]
    # sort this list by the number of the directory
    subdirs = sorted(subdirs, key=lambda x: int(x.split("/")[-1]))
    train_subdirs = subdirs[: int(len(subdirs) * train_validate_split)]
    validate_subdirs = subdirs[int(len(subdirs) * train_validate_split) :]

    def analyse_output(run_dir, target_file, write_to_file=False):
        run_dir = str(run_dir)
        try:
            output = Cp2kOutput(f"{run_dir}/output.out")
            output.ran_successfully()
            output.convergence()
            if output.completed and output.data["scf_converged"][0]:
                print(output.data["scf_converged"])
                output.parse_energies()
                output.parse_forces()

                structure_file = f"{run_dir}/structure.xyz"
                atoms = read(structure_file)
                atoms.info["total_energy"] = output.final_energy
                # print(squeeze(output.data["forces"])),float,shape=(len(atoms),3))
                atoms.set_array("forces", squeeze(output.data["forces"]))
                # Calculator has to be deleted, otherwise pymatgen will ignore the new data and use the previous results
                del atoms.calc

                if write_to_file:
                    write_xyz(
                        structure_file, atoms, columns=["symbols", "positions", "forces"]
                    )
                    write_xyz(
                        target_file,
                        atoms,
                        columns=["symbols", "positions", "forces"],
                        append=True,
                    )
                return True  # return True
            else:
                return False
        except ValueError as e:
            print(f"Error in {run_dir}: {e}")
            return False
        except FileNotFoundError as e:
            print(f"Error in {run_dir}: {e}")
            return False

    # open the train set file

    def read_dft_avaluations(set_name, set_dirs):
        with open(f"{iteration}/{set_name}.xyz", "a") as target_file:
            sucessful_runs = []
            for dir in set_dirs:
                exit_status = analyse_output(dir, target_file, write_to_file=False)
                sucessful_runs.append(exit_status)
            print(sucessful_runs)
            sucess_rate = sucessful_runs.count(True) / len(sucessful_runs) * 100
            print(f"Sucessful runs of {set_name}: {sucess_rate:2f}%")

    read_dft_avaluations("train", train_subdirs)
    read_dft_avaluations("validate", validate_subdirs)


def analysis_dft(dirs):
    import re

    with open(f"{dir}/output.out", "r") as output_file:
        data = output_file.read()

        total_energy_regex = re.compile(r"Total FORCE_EVAL.*\s(-?\d+.\d+)")
        no_of_warnings_regex = re.compile(
            r"The number of warnings for this run is : (\d+)"
        )
        timing_regex = re.compile(r"CP2K.*\s(-?\d+.\d+)")
        coordinates_regex = re.compile(
            r"\s+(\d+) \s+ \d\s+([A-Za-z]+)\s+(-*\d+.\d+)\s+(-*\d+.\d+)\s+(-*\d+.\d+)\n"
        )


  

if __name__ == "__main__":
    main()