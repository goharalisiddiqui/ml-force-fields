import os
import sys
# Add the path to the my modules so all scripts can import them
sys.path.append(os.path.join(os.path.dirname(__file__), 'drivers'))
sys.path.append(os.path.join(os.path.dirname(__file__), 'utils'))
sys.path.append(os.path.join(os.path.dirname(__file__), 'modules'))

from solvatedmd import SolvatedMD

AUTH_FILE = None#os.environ.get('AUTH_FILE', None)

settings = {}
settings['metad'] = True
al_module = SolvatedMD(system_name='Pd-cage-endoN',
                           run_name='test-solvated',
                           additional_files=['tip3p.mol'],
                           external_files={'mlff.pth': '/mnt/projects/sne/Gohar/5.PROJECT_ML_Potentials_for_MOFs/mlff_framework/runs/run4/iter1/mlff/mlff_deployed.pth'},
                           verbose=True,
                           push_notification_credentials_file=AUTH_FILE,
                           settings=settings)
al_module.execute()



    

