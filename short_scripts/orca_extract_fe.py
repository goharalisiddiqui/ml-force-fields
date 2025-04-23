import os
import sys
import argparse
import numpy as np
from pyorca import OrcaOutfile

sys.path.append(os.path.join(os.path.dirname(__file__), '..'))
from utils.io_coordinates import *
from utils.fs import *
from utils.io_misc import orca_engrad_reader

def parse_args():
    parser = argparse.ArgumentParser(description='Add Energy and Forces to trajectory file from a completed cp2k run')
    parser.add_argument('--input','-i', type=str, required=True, help='Input trajectory file')
    parser.add_argument('--output','-o', type=str, required=True, help='Output trajectory file')
    parser.add_argument('--orca_output', '-l', type=str, required=True, help='ORCA output file')
    parser.add_argument('--orca_engrad', '-g', type=str, required=False, help='ORCA engrad file', default=None)
    parser.add_argument("--meta",
                        metavar="KEY=VALUE",
                        nargs='*',
                        help="Set a number of key-value pairs to give metadata"
                             "(do not put spaces before or after the = sign). "
                             "If a value contains spaces, you should define "
                             "it with double quotes: "
                             'foo="this is a sentence". Note that '
                             "values are always treated as strings.")
    return parser.parse_args()

args = parse_args()


input_file = args.input
output_file = args.output
orca_output = args.orca_output
orca_engrad = args.orca_engrad
meta = parse_vars(args.meta)

assert os.path.exists(input_file), f"Input file {input_file} not found."
assert input_file.endswith(".xyz"), f"Input file {input_file} must be in XYZ format."
assert os.path.exists(orca_output), f"Output file {orca_output} not found."
if orca_engrad is None:
    orca_engrad = os.path.join(os.path.dirname(orca_output), "rundir/orca.engrad")
assert os.path.exists(orca_engrad), f"Output file {orca_engrad} not found."


with open(orca_output, 'r') as f:
    output = f.readlines()
for line in output:
    if "ORCA TERMINATED NORMALLY" in line:
        break
else:
    print("ORCA did not terminate normally. Exiting.")
    sys.exit()
    
    

orca_engrad = orca_engrad_reader(orca_engrad)
forces = orca_engrad["Forces"]
final_energy = orca_engrad["Total Energy"]
    
forces = np.array(forces)
forces = -1 * forces # ORCA gives energy gradient, not forces

# Unit conversion
forces = forces * 51.422086190832  # Hartree/bohr to eV/Angstrom
final_energy = final_energy * 27.211386245988  # Hartree to eV




structure = xyz_to_ase(input_file)

if len(structure) > 1:
    raise ValueError(f"Input file {input_file} contains more than one structure. Please provide a single structure file.")
structure = structure[0]



structure.info["total_energy"] = final_energy
structure.set_array("forces", forces)

structure.calc = None


# Write the XYZ file
output = ase_to_xyz(structure)
output_file = os.path.abspath(output_file)
    
os.makedirs(os.path.dirname(output_file), exist_ok=True)

with open(output_file, 'w') as f:
    f.write(output)
print(f"Wrote final structure, energy and forces to {output_file}")