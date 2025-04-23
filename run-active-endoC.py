import os
import sys
# Add the path to the my modules so all scripts can import them
sys.path.append(os.path.join(os.path.dirname(__file__), 'drivers'))
sys.path.append(os.path.join(os.path.dirname(__file__), 'utils'))
sys.path.append(os.path.join(os.path.dirname(__file__), 'modules'))

from activelearning import ActiveLearning

AUTH_FILE = None#os.environ.get('AUTH_FILE', None)

settings = {}
settings['cp2k_EPS_SCF'] = 1.0E-6
settings['metad'] = True
settings['n_replicas'] = 10
settings['specorder'] = ["H", "C", "Pd", "N"]

settings["md_fail_check"] = {
            "iterval": 1,
            "filename": "COLVAR.fixed",
            "column_index": 1,
            "criterion_type": 'greater',
            "threshold": 10.0
        }
settings["md_fail_frame_check"] = {
            "method": 'COLVAR',
            "colvar_file": "COLVAR.fixed",
            "kwargs": {
                "metric": "rmsd",
                "criterion_type": 'greater',
                "threshold": 10.0
                },
        }

al_module = ActiveLearning(system_name='Pd-cage-endoC',
                           run_name='Pdcage-endoC_run2',
                           max_iterations=10,
                           verbose=True,
                           force_fresh=False,
                           modules=['cp2k', 'nequip', 'fixed', 'lammps'],
                           base_mlff='/mnt/projects/sne/Gohar/5.PROJECT_ML_Potentials_for_MOFs/mlff_framework/saved_runs/Pdcage-endoC/Pdcage-endoC_run1/iter20/mlff',
                           push_notification_credentials_file=AUTH_FILE,
                           settings=settings)
al_module.execute()



    

