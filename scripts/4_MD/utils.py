import os
import pandas as pd
from ase.io import read

def plumed_outfile_reader(plumed_outfile, columns = None, ignore_list = None, column_match = None, vstime = True):
    if not os.path.exists(plumed_outfile):
        raise FileNotFoundError(f"File {plumed_outfile} not found.")
    with open(plumed_outfile, 'r') as f:
        line = f.readline()
    if "FIELDS" not in line:
        raise ValueError(f"File {plumed_outfile} does not contain the correct header. Its probably not a PLUMED output file.")
    fields = line.split()[3:]
    if columns != None:
        if not all([col in fields for col in columns]):
            not_found = [col for col in columns if col not in fields]
            raise ValueError(f"Columns {not_found} not found in the PLUMED output file. Columns found are {fields}")
        columns = [field for field in fields if field in columns]
    else:
        columns = fields
    if ignore_list != None:
        columns = [col for col in columns if col not in ignore_list]
    if column_match != None:
        columns = [col for col in columns if column_match in col]
    column_positions = [fields.index(col) + 1 for col in columns]
    if vstime:
        column_positions = [0] + column_positions
        data = pd.read_csv(plumed_outfile, delim_whitespace=True, comment='#', header=None, usecols=column_positions, index_col=0)
    else:
        data = pd.read_csv(plumed_outfile, delim_whitespace=True, comment='#', header=None, usecols=column_positions, index_col=False)
    data.columns = columns

    return data

def read_lammpsTraj(ltraj_file, elem_type_dict=None):
    #Path of the trajectory file
    if not os.path.exists(ltraj_file):
        raise FileNotFoundError(f"LAMMPS_ANALYSE: File {ltraj_file} not found.")

    traj = read(ltraj_file, index=':')
    if elem_type_dict is not None:
        for frame in traj:
            atns = frame.get_atomic_numbers()
            for atn in atns:
                if str(atn) not in elem_type_dict.keys():
                    raise ValueError(f"LAMMPS_ANALYSE: Element type {atn} not found in the dictionary.")
            correct_atn = [elem_type_dict[str(elem)] for elem in atns]
            frame.set_atomic_numbers(correct_atn)
    return traj