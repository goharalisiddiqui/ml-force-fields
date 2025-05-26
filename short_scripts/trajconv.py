import os
import sys
import argparse
from ase.data import atomic_numbers


sys.path.append(os.path.join(os.path.dirname(__file__), '..'))
from snemlff.utils.coordinates_io import *
from snemlff.utils.filesystem import *

def parse_args():
    parser = argparse.ArgumentParser(description='Convert trajectory file format')
    parser.add_argument('--input','-i', type=str, required=True, help='Input trajectory file')
    parser.add_argument('--output','-o', type=str, required=True, help='Output trajectory file')
    parser.add_argument("--meta",
                        metavar="KEY=VALUE",
                        nargs='*',
                        help="Set a number of key-value pairs to give metadata"
                             "(do not put spaces before or after the = sign). "
                             "If a value contains spaces, you should define "
                             "it with double quotes: "
                             'foo="this is a sentence". Note that '
                             "values are always treated as strings.")
    parser.add_argument('--step', type=int, default=1, help='Steps to skip')
    parser.add_argument('--maxsteps', type=int, default=0, help='Maximum Steps to convert')
    return parser.parse_args()

args = parse_args()

input_file = args.input
output_file = args.output
meta = parse_vars(args.meta)

assert os.path.exists(input_file), f"File {input_file} not found."

if '/' in output_file and not os.path.exists(os.path.dirname(output_file)):
    os.makedirs(os.path.dirname(output_file))

print(f"Converting {input_file} to {output_file} with step {args.step}")
if input_file.endswith(".traj"):
    if "specorder" not in meta:
        print("Warning: specorder not found in metadata. Writing LAMMPS data file without spec_order. This almost definitely lead to discrepancies in the atom identities.")
    atoms = lammpsdump_to_ase(input_file, step=args.step, stop=args.maxsteps)
elif input_file.endswith(".lammps"):
    info = {}
    if 'read_units' in meta.keys():
        info['units'] = meta['read_units']
    if 'read_atom_style' in meta.keys():
        info['atom_style'] = meta['read_atom_style']
    atoms = lammpsdata_to_ase(input_file, extra_info=info, step=args.step, stop=args.maxsteps)
elif input_file.endswith(".pdb"):
    atoms = pdb_to_ase(input_file, step=args.step, stop=args.maxsteps)
elif input_file.endswith(".xyz"):
    atoms = xyz_to_ase(input_file, step=args.step, stop=args.maxsteps)
else:
    raise ValueError(f"Unsupported file format for input file {input_file}")

if 'specorder' in meta:
    specorder = meta['specorder'].split()
    # for atom in atoms:
    #     print()
    symbols = []
    atns = []
    for species_index in atoms[0].numbers.tolist():
        if species_index > len(specorder):
            raise ValueError(f"Species index {species_index-1} is out of bounds for species order {specorder}")
        symbols.append(specorder[species_index-1])
        atns.append(atomic_numbers[symbols[-1]])
    for atom in atoms:
        atom.set_atomic_numbers(atns)
        atom.set_chemical_symbols(symbols)

print(f"Read {len(atoms)} frames from {input_file}")

# if args.step > 1:
#     atoms = atoms[::args.step]
#     print(f"Skipped every {args.step} frames. Now {len(atoms)} frames left.")


if output_file.endswith(".traj"):
    data = ase_to_lammpsdata(atoms, extra_info=meta)
if output_file.endswith(".lammps"):
    info = {}
    if 'write_units' in meta.keys():
        info['units'] = meta['write_units']
    if 'write_atom_style' in meta.keys():
        info['atom_style'] = meta['write_atom_style']
    
    data = ase_to_lammpsdata(atoms, extra_info=info)
elif output_file.endswith(".pdb"):
    data = ase_to_pdb(atoms)
elif output_file.endswith(".xyz"):
    data = ase_to_xyz(atoms)
else:
    raise ValueError(f"Unsupported file format for output file {output_file}")

with open(output_file, 'w') as f:
    f.write(data)
print(f"Converted {input_file} to {output_file}")