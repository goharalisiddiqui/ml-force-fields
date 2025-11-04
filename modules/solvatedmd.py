import os 
import os 
from time import sleep
from typing import List, Dict
import sys
import subprocess
import MDAnalysis as mda
from MDAnalysis.transformations.boxdimensions import set_dimensions
from MDAnalysis.transformations.translate import center_in_box
from MDAnalysis.coordinates.LAMMPS import DATAWriter
import ase

from snemlff.utils.filesystem import *
from snemlff.utils.coordinates_io import *

GROMACS_TYPE_TO_LAMMPS_TYPE = {
    'HA': '1',
    'CM': '2',
    'CH': '2',
    'PD': '3',
    'Y1': '4',
    'Y2': '4',
    'Y3': '4',
    'Y4': '4',
    'Y5': '4',
    'Y6': '4',
    'Y7': '4',
    'Y8': '4',
    'Y9': '4',
}

LAMMPS_TYPES = {
    '1': 'H',
    '2': 'C',
    '3': 'Pd',
    '4': 'N',
}

class SolvatedMD:
    def __init__(self, system_name: str,
                 run_name: str, 
                 input_root: str = os.path.join(os.getcwd(), "input"),
                 run_root: str = os.path.join(os.getcwd(), "runs"),
                 module: str = 'lammps',
                 verbose: bool = False,
                 push_notification_credentials_file: str = None,
                 additional_files: List[str] = [],
                 input_filename: str = 'lammps_solvated.in',
                 topology_file: str = 'solvate_topol.top',
                 configuration_file: str = 'solvate_conf.gro',
                 external_files: Dict = {},
                 settings = {}):
        assert not None in [system_name, run_name, input_root, verbose]
        assert input_root.startswith('/'), "input root must be an absolute path"
        assert run_root, "run root must be a non-empty string"
        system_input_dir = os.path.join(input_root, system_name)
        assert os.path.exists(system_input_dir), "Input for the system {system_name} not found."
        assert isinstance(settings, dict), "Settings must be a dictionary."
        
        ###################################################
        # Check if all necessary input files are present
        ###################################################
        input_files = [input_filename, topology_file, configuration_file]
        check = [os.path.exists(os.path.join(system_input_dir, file)) for file in input_files]
        assert all(check), f"Solvated MD: Missing input files {[a for a in input_files if check[input_files.index(a)] == False]}"
        
        ###################################################
        # Make the run directory
        ###################################################
        if not os.path.exists(run_root):
            os.makedirs(run_root)
            os.makedirs(run_root)
        run_dir = os.path.join(run_root, run_name)
        
        ###################################################
        # Copy stdout and stderr to a log file
        ###################################################
        log_file = os.path.join(run_dir, f"solvatedmd.log")
        if os.path.exists(log_file):
            backup_move(log_file)
        tee = subprocess.Popen(["tee", log_file], stdin=subprocess.PIPE)
        # Cause tee's stdin to get a copy of our stdin/stdout (as well as that
        # of any child processes we spawn)
        os.dup2(tee.stdin.fileno(), sys.stdout.fileno())
        os.dup2(tee.stdin.fileno(), sys.stderr.fileno())
        
        ###################################################
        # Check if iterations exist from previous run
        ###################################################
        if os.path.exists(run_dir):
            raise ValueError(f"Solvated MD: Run directory {run_dir} already exists.")
            # backup_move(run_dir)
            # print(f"Solvated MD: Backed up existing run directory {run_dir}") if verbose else None
        os.makedirs(run_dir, exist_ok=True)
            
        ###################################################
        # Set class variables
        ###################################################
        self.system_name = system_name
        self.system_input_dir = system_input_dir
        self.run_name = run_name
        self.input_root = input_root
        self.run_root = run_root
        self.run_dir = run_dir
        self.module = module
        self.verbose = verbose
        self.additional_files = additional_files
        self.external_files = external_files
        self.input_filename = input_filename
        self.topology_file = topology_file
        self.configuration_file = configuration_file
        self.meta = settings
        self.md = None
        self.file_dir = os.path.dirname(os.path.abspath(__file__))
        

        ###################################################
        # Collect meta data about the structure
        ###################################################
        structure = any_to_ase(os.path.join(system_input_dir, configuration_file))
        if len(structure) != 1:
            raise ValueError(f"Solvated MD: More than one structure found in {configuration_file}.")
        structure = structure[0]
        coordinates = structure.get_positions()
        cell = structure.get_cell()
        if (cell == 0).all():
            buffer = 5.0
            xmin, ymin, zmin = coordinates.min(axis=0) 
            xmax, ymax, zmax = coordinates.max(axis=0)
            x, y, z = xmax, ymax, zmax # FIXME: Find a better way to do this
            x, y, z = x + buffer, y + buffer, z + buffer
            x, y, z = int(x), int(y), int(z)
            cell = array([[x, 0, 0], [0, y, 0], [0, 0, z]]).astype(float)
        self.meta["cell"] = cell
        self.meta["specorder"] = ["H", "C", "Pd", "N"]
        if 'dmso' in self.input_filename.lower():
            self.meta["specorder_full"] = ["H", "C", "Pd", "N", "Cl", "S", "O", "C", "H"]
        else:
            self.meta["specorder_full"] = ["H", "C", "Pd", "N", "O", "H", "Cl"]
        self.meta["lammps_atom_style"] = "full"
        

    def execute(self, slurm_settings=None):
        self.set_mdengine(self.module)
        if slurm_settings is not None:
            self.md.slurm_settings.update(slurm_settings)
        self.md.run(dry_run=False)
        print(f"Solvated MD {self.run_name}: MD engine started.")
        
    def get_initial_ase(self):
        import numpy as np
        
        topol = os.path.abspath(os.path.join(self.system_input_dir, self.topology_file))
        conf = os.path.abspath(os.path.join(self.system_input_dir, self.configuration_file))
        u = mda.Universe(topol, topology_format='ITP')
        u.load_new(conf, format='GRO')
        u.atoms.types = [GROMACS_TYPE_TO_LAMMPS_TYPE[atom.type] for atom in u.atoms]
        
        transform = [
            set_dimensions(np.array([29.4, 29.4, 29.4, 90, 90, 90])),
            center_in_box(u.atoms)
        ]
                     
        u.trajectory.add_transformations(*transform)
        
        elements = [LAMMPS_TYPES[t] for t in u.atoms.types]
        
        atoms = ase.Atoms(symbols=elements, 
                          positions=u.atoms.positions, 
                          cell=u.dimensions[:3], 
                          charges=u.atoms.charges,
                          pbc=True)
        
        return atoms
    
    def set_mdengine(self, md_name):
        self.md = None
        if md_name == "lammps":
            from snemlff.drivers.mdengines.lammps import lammps_driver
            
            md_dir = os.path.abspath(os.path.join(self.run_dir, "md_solvated"))
            input_file = os.path.abspath(os.path.join(self.system_input_dir, self.input_filename))
            initial_conf = os.path.abspath(os.path.join(self.system_input_dir, self.configuration_file))
            md = lammps_driver(input_file = input_file, 
                                    run_name=self.run_name + f"_solvated",
                                    run_dir=md_dir,
                                    verbose=self.verbose,
                                    meta=self.meta)
            initial_structure = self.get_initial_ase()
            md.add_coordinates_file(source=initial_structure, dest="data.lammps")
            md.add_coordinates_file(source=initial_structure, dest="reference_structure.pdb")
            for fn, path in self.external_files.items():
                if not os.path.exists(path):
                    raise ValueError(f"Solvated MD {self.run_name}: External file {path} not found.")
                md.add_binary_file(source=path, dest=fn)
            for fn in self.additional_files:
                path = os.path.join(self.system_input_dir, fn)
                if not os.path.exists(path):
                    raise ValueError(f"Solvated MD {self.run_name}: Additional file {fn} at {path} not found.")
                md.add_binary_file(source=path, dest=fn)
            
            md.slurm_precommands.append("nequip-compile --input-path mlff.nequip.zip --output-path mlff.nequip.pt2 --device cuda --mode aotinductor --target pair_nequip")
            script_path = os.path.abspath(os.path.join(os.getcwd(), "./short_scripts/trajconv.py"))
            md.slurm_commands.append(f"python {script_path} -i system.traj -o traj_system.pdb --meta specorder=\"{' '.join(self.meta['specorder_full'])}\"")
            md.slurm_commands.append(f"python {script_path} -i cage.traj -o traj_cage.pdb --meta specorder=\"{' '.join(self.meta['specorder'])}\"")
            self.md = md
            
            self.md.slurm_settings["partition"] = "gpucloud"
            self.md.slurm_settings["time"] = "20-00:00:00"
            self.md.slurm_settings["gres"] = "gpu:1"
            
        else:
            raise ValueError(f"Solvated MD {self.run_name}: MD engine {md_name} not supported yet.")
        
    @staticmethod
    def wait_for_runs(runs):
        for run in runs:
            while run.is_job_running():
                sleep(5)