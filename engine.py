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
settings['metad'] = False
settings['n_replicas'] = 10
settings['specorder'] = ["H", "C", "Pd", "N"]
al_module = ActiveLearning(system_name='Pd-cage-endoC',
                           run_name='Pdcage-endoC_run1',
                           max_iterations=10,
                           verbose=True,
                           force_fresh=False,
                           modules=['cp2k', 'nequip', 'fixed', 'lammps'],
                           push_notification_credentials_file=AUTH_FILE,
                           settings=settings)
al_module.execute()



    

