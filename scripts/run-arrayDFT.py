import os
import sys

sys.path.append(os.getcwd())
from snemlff.modules.dftarray import DftArray

AUTH_FILE = None#os.environ.get('AUTH_FILE', None)

meta = {}
meta["specorder"] = ["H", "C", "Pd", "N"]
meta["cp2k_EPS_SCF"] = 1.0E-6

dfta_module = DftArray(system_name='Pd-cage-endoC',
                           run_name='Pdcage-endoC_charge',
                           verbose=True,
                           push_notification_credentials_file=AUTH_FILE,
                           module = 'cp2k',
                           structures_file='/mnt/projects/sne/Gohar/5.PROJECT_ML_Potentials_for_MOFs/mlff_framework-dev/saved_runs/Pd-cage/endoC/datasets/cp2k_ver1.xyz',
                           meta=meta)
dfta_module.execute(wait_for_dft=False)



    

