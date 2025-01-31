import os
import sys
from time import sleep
# Add the path to the engine module to the system path
sys.path.append(os.path.join(os.path.dirname(__file__), 'drivers'))
sys.path.append(os.path.join(os.path.dirname(__file__), 'utils'))
sys.path.append(os.path.join(os.path.dirname(__file__), 'modules'))

from activelearning import ActiveLearning

al_module = ActiveLearning(system_name='Pd-cage-endoN',
                           run_name='testrun',
                           max_iterations=5,
                           verbose=True)
al_module.execute()



    

