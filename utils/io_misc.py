import os
import pandas as pd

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
        data = pd.read_csv(plumed_outfile, sep='\s+', comment='#', header=None, usecols=column_positions, index_col=0)
    else:
        data = pd.read_csv(plumed_outfile, sep='\s+', comment='#', header=None, usecols=column_positions, index_col=False)
    data.columns = columns

    return data