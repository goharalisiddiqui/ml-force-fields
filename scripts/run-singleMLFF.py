import os
import sys

sys.path.append(os.getcwd())
from snemlff.modules.singlemlff import SingleMLFF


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

endo_type = "endoN"
# single train data file
structures = [f"/mnt/projects/sne/Gohar/5.PROJECT_ML_Potentials_for_MOFs/mlff_framework-dev/saved_runs/Pd-cage/{endo_type}/datasets/cp2k_ver1.xyz"]


mlff = SingleMLFF(system_name=f"Pd-cage-{endo_type}",
                           run_name=f"Pdcage-{endo_type}-nequip-train-ver1",
                           verbose=True,
                           structures = structures,
                           module = 'nequip',
                           meta=meta)
mlff.execute(slurm_settings={
    'partition': 'wom',
    'time': '48:00:00',
    'gres': 'gpu:1',
})

