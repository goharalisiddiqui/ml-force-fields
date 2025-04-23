from itertools import islice
import os
from tqdm import tqdm
import argparse

def parse_args():
    parser = argparse.ArgumentParser(description='Convert trajectory file format')
    parser.add_argument('--input','-i', type=str, required=True, help='Input trajectory file')
    parser.add_argument('--output','-o', type=str, required=True, help='Output trajectory file')
    parser.add_argument('--nlines','-n', type=int, required=True, help='Number of lines to in a block (Timestep)')
    parser.add_argument('--step','-s', type=int, default=1, help='Steps to skip')
    return parser.parse_args()

args = parse_args()

input_file = args.input
output_file = args.output

ifilename=args.input
ofilename=args.output

if os.path.exists(ofilename):
    raise FileExistsError(f"{ofilename} already exists. Please remove it before running this script.")

p=args.nlines
s=args.step

print(f"Calculating number of lines in {ifilename}")
tn = sum(1 for _ in open(ifilename))

block=0

print(f"Number of lines in {ifilename}: {tn}")
print("Starting to trim trajectory file")
with open(ofilename, "a") as of:
    with open(ifilename, "r") as f:
        for i in tqdm(range(0, tn, p * s)):
            for line in islice(f, 0, p):
                of.write(line)
            for line in islice(f, 0, p * (s - 1)):
                continue