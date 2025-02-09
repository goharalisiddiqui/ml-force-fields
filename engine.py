import os
import sys
# Add the path to the my modules so all scripts can import them
sys.path.append(os.path.join(os.path.dirname(__file__), 'drivers'))
sys.path.append(os.path.join(os.path.dirname(__file__), 'utils'))
sys.path.append(os.path.join(os.path.dirname(__file__), 'modules'))

from activelearning import ActiveLearning

AUTH_FILE = os.environ.get('AUTH_FILE', None)

settings = {}
settings['cp2k_EPS_SCF'] = 1.0E-4
settings['metad'] = True
settings['n_replicas'] = 10
al_module = ActiveLearning(system_name='Pd-cage-endoN',
                           run_name='run4',
                           max_iterations=10,
                           verbose=True,
                           force_fresh=False,
                           push_notification_credentials_file=AUTH_FILE,
                           settings=settings)
al_module.execute()



    

