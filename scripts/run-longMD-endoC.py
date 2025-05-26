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

md = SingleMD(system_name='Pd-cage-endoC',
                           run_name='Pdcage-endoC-longMD_10ns-allegro_cp2k-3',
                           external_files={'mlff.pth': '/mnt/projects/sne/Gohar/5.PROJECT_ML_Potentials_for_MOFs/mlff_framework/saved_runs/Pdcage-endoC/Pdcage-endoC-allegro-cp2k-1/mlff_deployed.pth'},
                           verbose=True,
                           push_notification_credentials_file=AUTH_FILE,
                           input_filename='lammps_long_allegro.in',
                           settings=settings)

md.set_mdengine()
md.md.slurm_settings['time'] = '20-00:00:00'
md.md.slurm_settings['ntasks'] = '1'
md.md.slurm_settings['mem'] = '16GB'
md.md.slurm_settings['partition'] = 'gpucloud'
md.md.slurm_settings['gres'] = 'shard:4'
md.md.slurm_settings['cpus-per-task'] = '8'
md.execute()



    

