import os
import sys
# Add the path to the my modules so all scripts can import them
sys.path.append(os.path.join(os.path.dirname(__file__), 'drivers'))
sys.path.append(os.path.join(os.path.dirname(__file__), 'utils'))
sys.path.append(os.path.join(os.path.dirname(__file__), 'modules'))

from singlemd import SingleMD

AUTH_FILE = None#os.environ.get('AUTH_FILE', None)

settings = {}
settings["specorder"] = ["H", "C", "Pd", "N"]
settings["lammps_atom_style"] = "full"

al_module = SingleMD(system_name='Pd-cage-endoC',
                           run_name='Pdcage-endoC-long-2',
                           additional_files=['plumed.dat'],
                           external_files={'mlff.pth': '/mnt/projects/sne/Gohar/5.PROJECT_ML_Potentials_for_MOFs/mlff_framework/runs/Pdcage-endoC_run1/iter20/mlff/mlff_deployed.pth'},
                           verbose=True,
                           push_notification_credentials_file=AUTH_FILE,
                           input_filename='lammps_long.in',
                           settings=settings)
al_module.execute()



    

