#! .venv/bin/python
import os
import argparse


parser = argparse.ArgumentParser(prog="LAMMPSinput",description='Create LAMMPS input file for Pd_Cage')
parser.add_argument('-d', "--dir", required=True, dest="simulation_directory", help="Directory of the simulation")

args = parser.parse_args()

simulation_directory = args.simulation_directory
colvar_file = f"{simulation_directory}/COLVAR"

metric = "CV"
threshold = 2.0

if not os.path.exists(colvar_file):
    print("False", end="")
    exit()

with open(colvar_file, 'r') as f:
    lines = f.readlines()

if len(lines) < 2:
    print("False", end="")
    exit()

header = lines[0]
if not header.startswith("#!"):
    print("False", end="")
    exit()
metric_col = header.split().index(metric) - 2


while lines[-1].isspace():
    lines = lines[:-1]


last_line = lines[-1].split()

if len(last_line) < metric_col + 1:
    print("False", end="")
    exit()
metric_value = float(last_line[metric_col])
if metric_value > threshold:
    print("True", end="")
else:
    print("False", end="")