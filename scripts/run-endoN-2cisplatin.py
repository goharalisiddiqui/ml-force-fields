import os
import sys
# Add the path to the my modules so all scripts can import them
sys.path.append(os.path.join(os.path.dirname(__file__), 'drivers'))
sys.path.append(os.path.join(os.path.dirname(__file__), 'utils'))
sys.path.append(os.path.join(os.path.dirname(__file__), 'modules'))

from activelearning import ActiveLearning

AUTH_FILE = os.environ.get('AUTH_FILE', None)

settings = {}
settings['cp2k_EPS_SCF'] = 1.0E-6
settings['metad'] = True
settings['n_replicas'] = 10
settings['specorder'] = ["H", "C", "Pd", "N", "Pt", "Cl"]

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


al_module = ActiveLearning(system_name='Pd-cage-endoN-2cisplatin',
                           run_name='Pdcage-endoC-2cisplatin_run1',
                           max_iterations=20,
                           verbose=True,
                           force_fresh=False,
                           modules=['cp2k', 'nequip', 'fixed', 'lammps'],
                           push_notification_credentials_file=AUTH_FILE,
                           settings=settings)
al_module.execute()



    

