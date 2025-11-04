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

class SingleDFT:
    def __init__(self, system_name: str,
                 run_name: str, 
                 input_root: str = os.path.dirname(os.path.dirname(__file__)) + "/input",
                 run_root: str = os.path.dirname(os.path.dirname(__file__)) + "/runs",
                 module: str = 'cp2k',
                 verbose: bool = False,
                 push_notification_credentials_file: str = None,
                 additional_files: List[str] = [],
                 external_files: Dict = {},
                 input_filename: str = None,
                 meta = {}):
        assert not None in [system_name, run_name, input_root, verbose]
        assert input_root.startswith('/'), "input root must be an absolute path"
        assert run_root, "run root must be a non-empty string"
        system_input_dir = os.path.join(input_root, system_name)
        assert os.path.exists(system_input_dir), f"Input for the system {system_name} not found."
        assert isinstance(meta, dict), "Settings must be a dictionary."
        assert module in ["orca", "cp2k"], "Module must be one of 'orca' or 'cp2k'."
        
        ###################################################
        # Default input filename
        ###################################################
        if input_filename is None:
            if module == "orca":
                input_filename = "orca.in"
            elif module == "cp2k":
                input_filename = "cp2k.in"
        
        ###################################################
        # Check if all necessary input files are present
        ###################################################
        input_files = [input_filename, "relaxed_structure.pdb"]
        check = [os.path.exists(os.path.join(system_input_dir, file)) for file in input_files]
        assert all(check), f"Single DFT: Missing input files {[a for a in input_files if check[input_files.index(a)] == False]}"
        
        ###################################################
        # Make the run directory
        ###################################################
        if not os.path.exists(run_root):
            os.makedirs(run_root)
        run_dir = os.path.join(run_root, run_name)
        
        ###################################################
        # Copy stdout and stderr to a log file
        ###################################################
        log_file = os.path.join(run_dir, f"singledft.log")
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
            raise ValueError(f"Single DFT: Run directory {run_dir} already exists.")
            # backup_move(run_dir)
            # print(f"Single DFT: Backed up existing run directory {run_dir}") if verbose else None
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
        self.meta = meta
        self.dft = None
        self.file_dir = os.path.dirname(os.path.abspath(__file__))
        

        ###################################################
        # Collect meta data about the structure
        ###################################################
        structure = pdb_to_ase(os.path.join(system_input_dir, "relaxed_structure.pdb"))
        if len(structure) != 1:
            raise ValueError(f"Single DFT: More than one structure found in relaxed_structure.pdb")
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
            raise ValueError(f"Single DFT: specorder not found in meta.")
        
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
                print("Single DFT: Push notifications enabled.") if verbose else None
            else:
                print("Single DFT: Credentials file for push notifications present but unuseable.") if verbose else None
        else:
            print("Single DFT: Could not get credentials for push notification.") if verbose else None  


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
        self.set_dftengine(self.module)
        self.dft.run(dry_run=False)
        print(f"Single DFT {self.run_name}: DFT engine started.")
        self.send_push_notification(f"Single DFT {self.run_name}: DFT engine started.")
        # self.wait_for_runs([self.dft])
    
    def set_dftengine(self, driver_name):
        self.dft = None
        run_name = "dft"
        dft_dir = os.path.abspath(os.path.join(self.run_dir, run_name))
        input_file = os.path.abspath(os.path.join(self.system_input_dir, self.input_filename))
        structure_file = os.path.abspath(os.path.join(self.system_input_dir, "relaxed_structure.pdb"))
        if driver_name == "cp2k":
            from dftengines.cp2k import cp2k_driver
            cp2k_sets = os.path.abspath(os.path.join(self.file_dir, "../cp2k_sets"))
            dft = cp2k_driver(input_file = input_file,
                                run_name=self.run_name + "_" + run_name,
                                run_dir=dft_dir,
                                verbose=self.verbose,
                                meta=self.meta)
            dft.template_input_script({"${X_LATTICE_VECTOR}": f"{self.meta['cell'][0][0]} {self.meta['cell'][0][1]} {self.meta['cell'][0][2]}",
                                            "${Y_LATTICE_VECTOR}": f"{self.meta['cell'][1][0]} {self.meta['cell'][1][1]} {self.meta['cell'][1][2]}",
                                            "${Z_LATTICE_VECTOR}": f"{self.meta['cell'][2][0]} {self.meta['cell'][2][1]} {self.meta['cell'][2][2]}",
                                            "${EPS_SCF}": str(self.meta['cp2k_EPS_SCF'])})
            dft.add_coordinates_file(source=structure_file, dest="structure.xyz")
            dft.add_runtime_env("CP2K_DATA_DIR", cp2k_sets)
            dft.slurm_settings['ntasks'] = "4"
            dft.slurm_settings['time'] = "8-00:00:00"
            dft.slurm_settings['cpus-per-task'] = "8"

        elif driver_name == "orca":
            from dftengines.orca import orca_driver
            dft = orca_driver(input_file = input_file,
                                run_name=self.run_name + "_" + run_name,
                                run_dir=dft_dir,
                                verbose=self.verbose,
                                meta=self.meta)
            dft.add_coordinates_file(source=structure_file, dest="structure.xyz", extxyz=False)
            dft.slurm_settings['ntasks'] = "4"
            dft.slurm_settings['time'] = "8-00:00:00"
            dft.slurm_settings['cpus-per-task'] = "8"
            
            
            
        else:
            raise ValueError(f"DFT Array {self.run_name}: DFT engine {driver_name} not supported yet.")
        self.dft = dft
        
    @staticmethod
    def wait_for_runs(runs):
        for run in runs:
            while run.is_job_running():
                sleep(5)