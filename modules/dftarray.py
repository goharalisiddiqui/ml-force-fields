import os 
from time import sleep
import shutil
from typing import List, Dict
import sys
import subprocess
import http.client, urllib
import ase
import pickle
import warnings

from snemlff.utils.filesystem import *
from snemlff.utils.coordinates_io import *

class DftArray:
    def __init__(self, system_name: str,
                 run_name: str,
                 structures_file: str,
                 input_root: str = os.path.join(os.getcwd(), "input"),
                 run_root: str = os.path.join(os.getcwd(), "runs"),
                 module: str = 'cp2k',
                 verbose: bool = False,
                 force_fresh = False,
                 push_notification_credentials_file: str = None,
                 additional_files: List[str] = [],
                 external_files: Dict = {},
                 input_filename: str = None,
                 meta = {}):
        assert not None in [system_name, run_name, input_root, structures_file, verbose]
        assert input_root.startswith('/'), "input root must be an absolute path"
        assert structures_file.startswith('/'), "input root must be an absolute path"
        assert run_root, "run root must be a non-empty string"
        system_input_dir = os.path.join(input_root, system_name)
        assert os.path.exists(system_input_dir), f"Input for the system {system_name} not found."
        assert isinstance(meta, dict), "meta must be a dictionary."
        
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
        input_files = [input_filename]
        check = [os.path.exists(os.path.join(system_input_dir, file)) for file in input_files]
        assert all(check), f"DFT Array: Missing input files {[a for a in input_files if check[input_files.index(a)] == False]}"
        
        ###################################################
        # Make the run directory
        ###################################################
        if not os.path.exists(run_root):
            os.makedirs(run_root)
        run_dir = os.path.join(run_root, run_name)
        
        ###################################################
        # Copy stdout and stderr to a log file
        ###################################################
        log_file = os.path.join(run_dir, f"dftarray.log")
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
        self.replicas = []
        if os.path.exists(run_dir):
            if force_fresh:
                raise ValueError(f"DFT Array: Run directory {run_dir} already exists.")
            assert os.path.exists(os.path.join(run_dir, "dftarray.pkl")), f"DFT Array: Run directory {run_dir} exists but no pickle file found."
            with open(os.path.join(run_dir, "dftarray.pkl"), "rb") as f:
                dfta = pickle.load(f)
                for replica in dfta.replicas:
                    old_run_name = replica.run_name.split("_")[-1]
                    new_replica = self.get_dftengine(old_run_name)
                    new_replica.load_from_module(replica)
                    self.replicas.append(new_replica)
                print(f"DFT Array: Loaded previous run from {run_dir}.") if verbose else None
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
        self.file_dir = os.path.dirname(os.path.abspath(__file__))
        

        ###################################################
        # Collect the structures
        ###################################################
        assert os.path.isfile(structures_file), f"DFT Array: Structures file {structures_file} is not a file."
        assert structures_file.endswith(".xyz"), f"DFT Array: Structures file {structures_file} is not an xyz file."
        self.all_structures = xyz_to_ase(structures_file)
        
        # FIXME: Check if all structures have the same number of atoms, plus further checks

        sample_structure = self.all_structures[0]
        coordinates = sample_structure.get_positions()
        cell = sample_structure.get_cell()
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
            raise ValueError(f"DFT Array: specorder not found in meta.")
        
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
                print("DFT Array: Push notifications enabled.") if verbose else None
            else:
                print("DFT Array: Credentials file for push notifications present but unuseable.") if verbose else None
        else:
            print("DFT Array: Could not get credentials for push notification.") if verbose else None  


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

    def execute(self, wait_for_dft=False):
        if len(self.replicas) > 0:
            warnings.warn(f"DFT Array {self.run_name}: DFT engines already started.")
        else:
            for ind, structure in enumerate(self.all_structures):
                self.replicas.append(self.get_dftengine(run_name=f"replica{ind+1}", structure=structure))
            for replica in self.replicas:
                replica.run(dry_run=True)
            print(f"DFT Array {self.run_name}: DFT engine started.")
            self.save_pickle()
        if wait_for_dft:
            print(f"DFT Array {self.run_name}: Waiting for DFT runs to finish.")
            self.wait_for_runs(self.replicas)
            print(f"DFT Array {self.run_name}: DFT runs finished.")
            self.send_push_notification(f"DFT Array {self.run_name}: DFT runs finished.")
            for replica in self.replicas:
                replica.write_final_singlepoint(dest="final_structure.xyz")
            
    
    def save_pickle(self):
        pk = os.path.join(self.run_dir, "dftarray.pkl")
        shutil.rmtree(pk, ignore_errors=True)
        with open(pk, "wb") as f:
            pickle.dump(self, f)
    
    def get_dftengine(self, 
                      run_name: str,
                      structure: ase.Atoms = None):
        dft_dir = os.path.abspath(os.path.join(self.run_dir, run_name))
        input_file = os.path.abspath(os.path.join(self.system_input_dir, self.input_filename))

        if self.module == "cp2k":
            from snemlff.drivers.dftengines.cp2k import cp2k_driver
            
            
            cp2k_sets = os.path.abspath(os.path.join(self.file_dir, "../../cp2k_sets"))
            dft = cp2k_driver(input_file = input_file,
                                run_name=self.run_name + "_" + run_name,
                                run_dir=dft_dir,
                                verbose=self.verbose,
                                meta=self.meta)
            dft.template_input_script({"${X_LATTICE_VECTOR}": f"{self.meta['cell'][0][0]} {self.meta['cell'][0][1]} {self.meta['cell'][0][2]}",
                                            "${Y_LATTICE_VECTOR}": f"{self.meta['cell'][1][0]} {self.meta['cell'][1][1]} {self.meta['cell'][1][2]}",
                                            "${Z_LATTICE_VECTOR}": f"{self.meta['cell'][2][0]} {self.meta['cell'][2][1]} {self.meta['cell'][2][2]}",
                                            "${EPS_SCF}": str(self.meta['cp2k_EPS_SCF'])})
            if structure is not None:
                dft.add_coordinates_file(source=structure, dest="structure.xyz")
            dft.add_runtime_env("CP2K_DATA_DIR", cp2k_sets)
            dft.slurm_settings['ntasks'] = "4"
            dft.slurm_settings['time'] = "8-00:00:00"
            dft.slurm_settings['cpus-per-task'] = "8"

        elif self.module == "orca":
            from snemlff.drivers.dftengines.orca import orca_driver
            
            dft = orca_driver(input_file = input_file,
                                run_name=self.run_name + "_" + run_name,
                                run_dir=dft_dir,
                                verbose=self.verbose,
                                meta=self.meta)
            dft.add_coordinates_file(source=structure, dest="structure.xyz", extxyz=False)
            dft.slurm_settings['ntasks'] = "4"
            dft.slurm_settings['time'] = "8-00:00:00"
            dft.slurm_settings['cpus-per-task'] = "8"
            
        else:
            raise ValueError(f"DFT Array {self.run_name}: DFT engine {self.module} not supported yet.")
        return dft
        
    @staticmethod
    def wait_for_runs(runs):
        for run in runs:
            while run.is_job_running():
                sleep(5)