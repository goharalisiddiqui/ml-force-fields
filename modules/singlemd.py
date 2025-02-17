import os 
import os 
from time import sleep
import shutil
from fs import *
import pickle
from typing import List, Dict
import sys
import subprocess
from io_coordinates import *
from collections import OrderedDict
import http.client, urllib

class SingleMD:
    def __init__(self, system_name: str,
                 run_name: str, 
                 input_root: str = os.path.dirname(os.path.dirname(__file__)) + "/input",
                 run_root: str = os.path.dirname(os.path.dirname(__file__)) + "/runs",
                 module: str = 'lammps',
                 verbose: bool = False,
                 push_notification_credentials_file: str = None,
                 additional_files: List[str] = [],
                 external_files: Dict = {},
                 input_filename: str = "lammps.in",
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
        input_files = [input_filename, "relaxed_structure.pdb"]
        check = [os.path.exists(os.path.join(system_input_dir, file)) for file in input_files]
        assert all(check), f"Single MD: Missing input files {[a for a in input_files if check[input_files.index(a)] == False]}"
        
        ###################################################
        # Make the run directory
        ###################################################
        if not os.path.exists(run_root):
            os.makedirs(run_root)
        run_dir = os.path.join(run_root, run_name)
        
        ###################################################
        # Copy stdout and stderr to a log file
        ###################################################
        log_file = os.path.join(run_dir, f"singlemd.log")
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
            raise ValueError(f"Single MD: Run directory {run_dir} already exists.")
            # backup_move(run_dir)
            # print(f"Single MD: Backed up existing run directory {run_dir}") if verbose else None
        os.makedirs(run_dir, exist_ok=True)
            
        ###################################################
        # Set class variables
        ###################################################
        self.system_name = system_name
        self.system_input_dir = system_input_dir
        self.input_filename = input_filename
        self.run_name = run_name
        self.input_root = input_root
        self.run_root = run_root
        self.run_dir = run_dir
        self.module = module
        self.verbose = verbose
        self.additional_files = additional_files
        self.external_files = external_files
        self.meta = settings
        self.md = None
        self.file_dir = os.path.dirname(os.path.abspath(__file__))
        

        ###################################################
        # Collect meta data about the structure
        ###################################################
        structure = pdb_to_ase(os.path.join(system_input_dir, "relaxed_structure.pdb"))
        if len(structure) != 1:
            raise ValueError(f"Single MD: More than one structure found in relaxed_structure.pdb")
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
        if "specorder" not in self.meta:
            raise ValueError(f"Single MD: specorder not found in settings.")
        if "lammps_atom_style" not in self.meta:
            self.meta["lammps_atom_style"] = "atomic"
        
        ###################################################
        # Setting up push notifications
        ###################################################
        if push_notification_credentials_file is not None and os.path.exists(push_notification_credentials_file):
            cred = {}
            with open(push_notification_credentials_file, "r") as f:
                lines = f.readlines()
                for line in lines:
                    key, value = line.strip().split("=")
                    cred[key] = value
            if all([key in cred for key in ["pushover_token", "pushover_user"]]):
                self.push_creds = cred 
                print("Single MD: Push notifications enabled.") if verbose else None
            else:
                print("Single MD: Credentials file for push notifications present but unuseable.") if verbose else None
        else:
            print("Single MD: Could not get credentials for push notification.") if verbose else None  


    def send_push_notification(self, message):
        if not hasattr(self, "push_creds"):
            return
        conn = http.client.HTTPSConnection("api.pushover.net:443")
        conn.request("POST", "/1/messages.json",
        urllib.parse.urlencode({
            "token": self.push_creds["pushover_token"],
            "user": self.push_creds["pushover_user"],
            "message": message,
        }), { "Content-type": "application/x-www-form-urlencoded" })
        conn.getresponse()

    def execute(self):
        self.set_mdengine(self.module)
        self.md.run(dry_run=False)
        print(f"Single MD {self.run_name}: MD engine started.")
        # self.wait_for_runs([self.md])
        self.send_push_notification(f"Single MD {self.run_name}: MD engine finished.")
    
    def set_mdengine(self, md_name):
        self.md = None
        if md_name == "lammps":
            from mdengines.lammps import lammps_driver
            
            md_dir = os.path.abspath(os.path.join(self.run_dir, "md_single"))
            input_file = os.path.abspath(os.path.join(self.system_input_dir, self.input_filename))
            initial_structure = os.path.abspath(os.path.join(self.system_input_dir, "relaxed_structure.pdb"))
            md = lammps_driver(input_file = input_file, 
                                    run_name=self.run_name + f"_single",
                                    run_dir=md_dir,
                                    verbose=self.verbose,
                                    meta=self.meta)
            md.add_coordinates_file(source=initial_structure, dest="data.lammps")
            md.add_coordinates_file(source=initial_structure, dest="reference_structure.pdb")
            for fn, path in self.external_files.items():
                if not os.path.exists(path):
                    raise ValueError(f"Single MD {self.run_name}: External file {path} not found.")
                md.add_binary_file(source=path, dest=fn)
            for fn in self.additional_files:
                path = os.path.join(self.system_input_dir, fn)
                if not os.path.exists(path):
                    raise ValueError(f"Single MD {self.run_name}: Additional file {fn} at {path} not found.")
                md.add_binary_file(source=path, dest=fn)
            md.slurm_settings['ntasks'] = "1"
            md.slurm_settings['time'] = "8-00:00:00"
            md.slurm_settings['cpus-per-task'] = "8"
            md.slurm_modules = ['openmpi/4.1.6']
            md.slurm_modules.append('python/3.12')
            md.slurm_modules.append('cuda/12.2')
            md.runtime_env = {"OMP_NUM_THREADS": "8"}
            prev_commands = md.slurm_commands
            md.slurm_commands = []
            md.slurm_commands.append('source /mnt/projects/sne/Gohar/software_deck/pyenv-ffmd/bin/activate')
            md.slurm_commands.append('module load /mnt/projects/sne/Gohar/software_deck/lammps/lib/modulefile')
            for command in prev_commands:
                md.slurm_commands.append(command)
            script_path = os.path.abspath(os.path.join(self.file_dir, "../short_scripts/trajconv.py"))
            md.slurm_commands.append(f"python {script_path} -i lammps.traj -o traj.pdb --meta specorder=\"{' '.join(self.meta['specorder'])}\"")
            md.meta
            self.md = md
        else:
            raise ValueError(f"Single MD {self.run_name}: MD engine {md_name} not supported yet.")
        
    @staticmethod
    def wait_for_runs(runs):
        for run in runs:
            while run.is_job_running():
                sleep(5)