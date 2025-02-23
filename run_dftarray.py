import os
import sys
# Add the path to the my modules so all scripts can import them
sys.path.append(os.path.join(os.path.dirname(__file__), 'drivers'))
sys.path.append(os.path.join(os.path.dirname(__file__), 'utils'))
sys.path.append(os.path.join(os.path.dirname(__file__), 'modules'))

from dftarray import DftArray

AUTH_FILE = os.environ.get('AUTH_FILE', None)

meta = {}
meta["specorder"] = ["H", "C", "Pd", "N"]
meta["cp2k_EPS_SCF"] = 1.0E-6

dfta_module = DftArray(system_name='Pd-cage-endoC',
                           run_name='Pdcage-endoC_dftarray2',
                           verbose=True,
                           push_notification_credentials_file=AUTH_FILE,
                           module = 'orca',
                           structures_file='/mnt/projects/sne/Gohar/5.PROJECT_ML_Potentials_for_MOFs/mlff_framework/saved_runs/Pdcage-endoC/Pdcage-endoC_run1/iter20/mlff/train_data.xyz',
                           meta=meta)
dfta_module.execute(wait_for_dft=False)



    

