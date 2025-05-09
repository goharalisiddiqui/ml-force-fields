import os
import sys
# Add the path to the my modules so all scripts can import them
sys.path.append(os.path.join(os.path.dirname(__file__), 'drivers'))
sys.path.append(os.path.join(os.path.dirname(__file__), 'utils'))
sys.path.append(os.path.join(os.path.dirname(__file__), 'modules'))

from solvatedmd import SolvatedMD

AUTH_FILE = None#os.environ.get('AUTH_FILE', None)

settings = {}
solv_module = SolvatedMD(system_name='Pd-cage-endoN',
                           run_name='Pd-cage-endoN-solvated-dmso-5',
                           additional_files=['dmso.mol'],
                           external_files={'mlff.pth': '/mnt/projects/sne/Gohar/5.PROJECT_ML_Potentials_for_MOFs/mlff_framework/saved_runs/Pdcage-endoN/Pdcage-endoN-nequip-cp2k-2/mlff/mlff_deployed.pth'},
                           verbose=True,
                           input_filename='lammps_solvated_dmso.in',
                           topology_file='Pdcage-endoN-VNFF-RESP/CAN.itp',
                           configuration_file='Pdcage-endoN-VNFF-RESP/conf.gro',
                           push_notification_credentials_file=AUTH_FILE,
                           settings=settings)
solv_module.execute(
    slurm_settings={'partition': 'wom',
                    'gres': 'shard:4',}
)



    

