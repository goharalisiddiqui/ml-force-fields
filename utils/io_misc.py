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


def orca_engrad_reader(engrad_file):
    assert os.path.exists(engrad_file), f"Output file {engrad_file} not found."
    with open(engrad_file, 'r') as f:
        engrad = f.readlines()
    fields = {}
    key = None
    data = []
    i = 0
    while True:
        if engrad[i].startswith("#"):
            if key is not None:
                if len(data) == 1:
                    if len(data[0]) == 1:
                        data = data[0][0]
                    else:
                        data = data[0]
                elif all(len(x) == 1 for x in data):
                    data = [x[0] for x in data]
                fields[key] = data
                key = None
                data = []
            while engrad[i] == "#\n":
                i += 1
            key = engrad[i][2:-1]
            i += 1
            while engrad[i] == "#\n":
                i += 1
        data.append([float(x) for x in engrad[i][:-1].split()])
        i += 1
        if i == len(engrad):
            if key is not None:
                if len(data) == 1:
                    if len(data[0]) == 1:
                        data = data[0][0]
                    else:
                        data = data[0]
                elif all(len(x) == 1 for x in data):
                    data = [x[0] for x in data]
                fields[key] = data
            break
    
    fields_final = {}
    ## Post processing
    for key, value in fields.items():
        if key == "Number of atoms":
            fields_final[key] = int(value)
        elif "The current total energy" in key:
            fields_final["Total Energy"] = value
        elif key == "The current gradient in Eh/bohr":
            assert len(value) == fields["Number of atoms"] * 3
            fields_final['Forces'] = [value[i:i+3] for i in range(0, len(value), 3)]
        else:
            fields_final[key] = value
    
    return fields_final