import MDAnalysis as mda

import numpy as np
import pandas as pd
import sys

from itertools import product
import gc

def calc_angle(v1, v2):
    v1_u = v1 / np.linalg.norm(v1)
    v2_u = v2 / np.linalg.norm(v2)
    
    dot_prod = np.dot(v1_u, v2_u)

    dot_prod = np.clip(dot_prod, -1.0, 1.0)

    angle = np.arccos(dot_prod)
    angle_degrees = np.degrees(angle)
    return angle_degrees

# Define variables
name = 'CEN_BFF'
folder_name = sys.argv[1]
run = sys.argv[2]

method = folder_name[:-1].split('_')[3]
ff     = folder_name[:-1].split('_')[2]
solvent   = folder_name[:-1].split('_')[-1]

# Iterate through all the runs
# Reset dataframe
df = pd.DataFrame()

# Define names for folders and files
folder = f'./{folder_name}'
top_name = f'{name}_md_{run}_center.gro'
traj_name = f'{name}_md_{run}_center.xtc'
out_name = f'{name}_md_{run}_data.csv'

top_file = f'{folder}{top_name}'
traj_file = f'{folder}{traj_name}'
out_file = f'{folder}{out_name}'

# Create MDA universe and read trajectory
u = mda.Universe(top_file, traj_file)

# Initialize arrays
angles = []
dists = []

# Iterate the trajectory and extract data 
for ts in u.trajectory:
    # Select atoms for the analysis (endo carbons of the middle phenyl ring in the linkers)
    g1 = u.select_atoms('name N9 N11')
    g2 = u.select_atoms('name N10 N12')

    # Define vectors between opposed linkers
    v1 = g1.positions[0] - g1.positions[1]
    v2 = g2.positions[0] - g2.positions[1]

    # Calculate angle between vectors defined
    angles.append(calc_angle(v1, v2))
    # Calculate distances between adjacent linkers
    dists.append(mda.lib.distances.distance_array(g1.positions, g2.positions, box=u.dimensions))

# Fill dataframe for each calculated value for the different runs
df[f'{method}_{solvent}_{ff}_angles'] = angles
df[f'{method}_{solvent}_{ff}_d1'] = [ d[0][0] for d in dists]
df[f'{method}_{solvent}_{ff}_d2'] = [ d[0][1] for d in dists]
df[f'{method}_{solvent}_{ff}_d3'] = [ d[1][0] for d in dists]
df[f'{method}_{solvent}_{ff}_d4'] = [ d[1][1] for d in dists]

# Save dataframe to file
df.to_csv(f'{out_file}', index=False)

# Clean up memory 
del u, df, angles, dists
gc.collect()

print(method, solvent, ff, 'finished')
