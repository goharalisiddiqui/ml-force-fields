import os
import sys
# Add the path to the my modules so all scripts can import them
sys.path.append(os.path.join(os.path.dirname(__file__), 'drivers'))
sys.path.append(os.path.join(os.path.dirname(__file__), 'utils'))
sys.path.append(os.path.join(os.path.dirname(__file__), 'modules'))

from evaluatemlff import EvaluateMLFF


meta = {}
meta["specorder"] = ["H", "C", "Pd", "N"]

## XYZ files in a single directory
structures_path = "/mnt/projects/sne/Gohar/5.PROJECT_ML_Potentials_for_MOFs/mlff_framework/saved_runs/Pdcage-endoN/singlepoints"
# structures_path = "/mnt/projects/sne/Gohar/5.PROJECT_ML_Potentials_for_MOFs/mlff_framework/input/Pd-cage-endoN/single_point"
file_list = os.listdir(structures_path)
structures = [os.path.join(structures_path, f) for f in file_list if f.endswith(".xyz")]
identifiers = [f.split(".")[0] for f in file_list if f.endswith(".xyz")]


## XYZ files in different numbered directories
# structures = []
# run_path = "/mnt/projects/sne/Gohar/5.PROJECT_ML_Potentials_for_MOFs/mlff_framework/saved_runs/Pdcage-endoC/Pdcage-endoC_dftarray"
# i = 1
# while True:
#     if os.path.exists(os.path.join(run_path, f"replica{i}")):
#         structures.append(os.path.join(run_path, f"replica{i}", "final_structure.xyz"))
#     else:
#         break
#     i += 1


## XYZ files in different arbitrary directories
# structures = []
# identifiers = []
# run_path = "/mnt/projects/sne/Gohar/5.PROJECT_ML_Potentials_for_MOFs/mlff_framework/saved_runs/Pdcage-endoN/minimizations"
# for dir in os.listdir(run_path):
#     print(os.path.join(run_path, dir, "md_single", "relaxed.xyz"))
#     if os.path.exists(os.path.join(run_path, dir, "md_single", "relaxed.xyz")):
#         structures.append(os.path.join(run_path, dir, f"md_single", "relaxed.xyz"))
#         identifiers.append(dir)



print(f"Found {len(structures)} structures.")

# print(structures)
# print(identifiers)
# exit()


evalmlff = EvaluateMLFF(system_name='Pd-cage-endoN',
                           run_name='Pdcage-endoN-evaluate-nequip_cp2k_2-singlepoints_2',
                           verbose=True,
                           structures = structures,
                           identifiers = identifiers,
                           module = "nequip",
                           training_dir = "/mnt/projects/sne/Gohar/5.PROJECT_ML_Potentials_for_MOFs/mlff_framework/saved_runs/Pdcage-endoN/Pdcage-endoN-nequip-cp2k-2/mlff/Pdcage-endoN-nequip-2",
                           meta=meta)
evalmlff.execute()



    

