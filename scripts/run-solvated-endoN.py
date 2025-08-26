import os
import sys

sys.path.append(os.getcwd())
from snemlff.modules.solvatedmd import SolvatedMD

AUTH_FILE = None#os.environ.get('AUTH_FILE', None)

settings = {}
solv_module = SolvatedMD(system_name='Pd-cage-endoN',
                           run_name='Pd-cage-endoN-solvated-dmso-3',
                           additional_files=['dmso.mol'],
                           external_files={'mlff.nequip.zip': '/mnt/projects/sne/Gohar/5.PROJECT_ML_Potentials_for_MOFs/mlff_framework-dev/saved_runs/Pd-cage/endoN/nequip-cp2k-1/mlff/model.nequip.zip'},
                           verbose=True,
                           input_filename='lammps_solvated_dmso.in',
                           topology_file='Pdcage-endoN-VNFF-RESP/CAN.itp',
                           configuration_file='Pdcage-endoN-VNFF-RESP/conf.gro',
                           push_notification_credentials_file=AUTH_FILE,
                           settings=settings)
solv_module.execute(
    slurm_settings={'partition': 'wom',
                    'gres': 'shard:4',
                    'mem': '10G',
                    }
)



    

