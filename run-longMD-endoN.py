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

md = SingleMD(system_name='Pd-cage-endoN',
                           run_name='Pdcage-endoN-longMD_10ns-allegro_cp2k-3',
                           external_files={'mlff.pth': '/mnt/projects/sne/Gohar/5.PROJECT_ML_Potentials_for_MOFs/mlff_framework/saved_runs/Pdcage-endoN/Pdcage-endoN-allegro-cp2k-1/mlff/mlff_deployed.pth'},
                           verbose=True,
                           push_notification_credentials_file=AUTH_FILE,
                           input_filename='lammps_long_allegro.in',
                           settings=settings)


md.set_mdengine()
md.md.slurm_settings['time'] = '20-00:00:00'
md.md.slurm_settings['ntasks'] = '1'
md.md.slurm_settings['mem'] = '16GB'
md.md.slurm_settings['partition'] = 'wom'
md.md.slurm_settings['gres'] = 'shard:4'
md.md.slurm_settings['cpus-per-task'] = '8'

md.md.slurm_modules[-1] = '/mnt/projects/sne/Gohar/software_deck/lammps-wom/lib/modulefile'
# md.md.runtime_env["ALLEGRO_DEBUG"] = "1"

# md.md.slurm_commands[-2] = f"srun --mpi=pmi2 -n $SLURM_NTASKS lmp -i lammps_long_allegro.in"

md.execute()



    
    

