import os
import sys
# Add the path to the my modules so all scripts can import them
sys.path.append(os.path.join(os.path.dirname(__file__), 'drivers'))
sys.path.append(os.path.join(os.path.dirname(__file__), 'utils'))
sys.path.append(os.path.join(os.path.dirname(__file__), 'modules'))

from singlemlff import SingleMLFF


meta = {}
meta["specorder"] = ["H", "C", "Pd", "N"]

# structures = []
# run_path = "/mnt/projects/sne/Gohar/5.PROJECT_ML_Potentials_for_MOFs/mlff_framework/saved_runs/Pdcage-endoC/Pdcage-endoC_dftarray"
# i = 1
# while True:
#     if os.path.exists(os.path.join(run_path, f"replica{i}")):
#         structures.append(os.path.join(run_path, f"replica{i}", "final_structure.xyz"))
#     else:
#         break
#     i += 1
    
# print(f"Found {len(structures)} structures.")

# if len(structures) < 10:
#     raise ValueError("Not enough structures found. Please provide at least 10 structures.")

# single train data file
structures = ["/mnt/projects/sne/Gohar/5.PROJECT_ML_Potentials_for_MOFs/mlff_framework/saved_runs/Pdcage-endoN/train_data/cp2k_ver1.xyz"]

mlff = SingleMLFF(system_name='Pd-cage-endoN',
                           run_name='Pdcage-endoN-nequip-2',
                           verbose=True,
                           structures = structures,
                           module = 'nequip',
                           meta=meta)
mlff.execute(slurm_settings={
    'partition': 'wom',
    'time': '48:00:00',
})

