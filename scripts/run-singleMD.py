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

al_module = SingleMD(system_name='Pd-cage-endoN',
                           run_name='Pdcage-endoN-test_wom',
                           external_files={'mlff.pth': '/mnt/projects/sne/Gohar/5.PROJECT_ML_Potentials_for_MOFs/mlff_framework/saved_runs/Pdcage-endoN/Pdcage-endoN_singlemlff/mlff/mlff_deployed.pth'},
                           verbose=True,
                           push_notification_credentials_file=AUTH_FILE,
                           input_filename='lammps_long.in',
                           settings=settings)

al_module.execute()


                        #    initial_structure_file='/mnt/projects/sne/Gohar/5.PROJECT_ML_Potentials_for_MOFs/mlff_framework/input/Pd-cage-endoN/single_point/endoN_semiopen_conf_5_sp.xyz',
                        #    initial_structure_file='/mnt/projects/sne/Gohar/5.PROJECT_ML_Potentials_for_MOFs/mlff_framework/input/Pd-cage-endoC/relaxed_structure.xyz',

    

