import pathlib
import sys
import os 
import subprocess
from time import sleep
import pickle
from typing import List, Dict, Optional, Any
import copy

from abc import ABC, abstractmethod

from gslibs.utils.filesystem import backup_move
from modules.utils.replicators import replicator_resolver
from mlff_framework.modules.single_base import SingleBase
from mlff_framework.modules.utils.monitors import MonitorBase


class ArrayBase(ABC):
    def __init__(self, 
                 system_name: str,
                 run_name: str, 
                 input_filename: str,
                 input_root: str,
                 run_dir: str,
                 replicator: Dict[str, Any],
                 coordinate_files: Dict[str, str] = {},
                 additional_files: List[str] = [],
                 external_files: Dict[str, str] = {},
                 copy_directories: Dict[str, str] = {},
                 slurm_settings: Optional[Dict[str, str]] = {},
                 slurm_preamble: Optional[List[str]] = [],
                 settings: Optional[Dict] = {},
                 extra_precommands: List[str] = [],
                 extra_postcommands: List[str] = [],
                 verbose: bool = True,
                 output_to_file: bool = True,
                 ):
        assert hasattr(self, 'module_name'), f"{type(self).__name__} must have a module_name attribute."
        assert hasattr(self, 'module_type'), f"{type(self).__name__} must have a module_type attribute."
        
        ###################################################
        # Check if all necessary inputs are present
        ###################################################
        assert input_root.startswith('/'), "Input root must be an absolute path"
        assert run_dir.startswith('/'), "Run root must be an absolute path"
        system_input_dir = os.path.join(input_root, system_name, self.module_type.split("_")[0], self.module_name)
        assert os.path.exists(system_input_dir), f"Input directory {system_input_dir} not found."
        
        ###################################################
        # Make the run directory
        ###################################################
        if not os.path.exists(run_dir):
            os.makedirs(run_dir)

        ###################################################
        # Copy stdout and stderr to a log file
        ###################################################
        if output_to_file:
            log_file = os.path.join(run_dir, f"{type(self).__name__}.log")
            if os.path.exists(log_file):
                backup_move(log_file)
            pathlib.Path(log_file).touch()
            tee = subprocess.Popen(["tee", log_file], stdin=subprocess.PIPE)
            # Cause tee's stdin to get a copy of our stdin/stdout (as well as that
            # of any child processes we spawn)
            os.dup2(tee.stdin.fileno(), sys.stdout.fileno())
            os.dup2(tee.stdin.fileno(), sys.stderr.fileno())
        
        ###################################################
        # Set up replicator
        ###################################################
        self.replicator = replicator_resolver(replicator)

        ###################################################
        # Set class variables
        ###################################################
        self.file_dir = os.path.dirname(os.path.abspath(__file__))
        self.system_name = system_name
        self.run_dir = run_dir
        self.run_name = run_name
        self.system_input_dir = system_input_dir
        self.input_filename = input_filename
        self.verbose = verbose
        self.coordinate_files = coordinate_files
        self.additional_files = additional_files
        self.external_files = external_files
        self.copy_directories = copy_directories
        self.slurm_settings = slurm_settings
        self.slurm_preamble = slurm_preamble
        self.settings = settings
        self.extra_precommands = extra_precommands
        self.extra_postcommands = extra_postcommands
        self.module = []
    
    def log_line(self, message: str):
        print(f"[{type(self).__name__} {self.run_name}]: {message}")
    
    def raise_error(self, message: str):
        raise ValueError(f"[{type(self).__name__} {self.run_name}]: {message}")

    @abstractmethod
    def create_first_replica(self) -> SingleBase:
        pass

    def prepare_module(self):
        if hasattr(self, 'module') and self.module is not None and len(self.module) > 0:
            self.raise_error(f"Module {self.run_name} already prepared.")
        self.module = []
        n_replicas = len(self.replicator)
        if n_replicas <= 0:
            self.raise_error("Number of replicas must be greater than zero.")
        initial_module = self.create_first_replica()
        self.module.append(initial_module)
        self.log_line(f"Prepared replica 1/{n_replicas}: {initial_module.run_name}")
        for i in range(1, n_replicas):
            new_module = copy.deepcopy(initial_module)
            new_module.run_name = f"replica_{i+1}"
            new_module.run_dir = os.path.join(self.run_dir, new_module.run_name)
            new_module.reinitialize_module()
            new_module.prepare_module(force=True)
            new_module = self.replicator.modify(new_module)
            self.module.append(new_module)
            self.log_line(f"Prepared replica {i+1}/{len(self.replicator)}: {new_module.run_name}")
    
    def execute(self, dry_run = False):
        if not hasattr(self, 'module') or self.module is None or len(self.module) == 0:
            self.prepare_module()
        for mod in self.module:
            mod.execute(dry_run=dry_run)
    
    def wait_for_runs(self, patience: int = 1):
        print_seq = ['|', '/', '-', '\\']
        idx = 0
        while self.is_running():
            print(print_seq[idx % len(print_seq)], end='\r', flush=True)
            idx += 1
            sleep(patience)
    
    def wait_and_monitor_runs(self, monitor: MonitorBase, patience: int = 1):
        print_seq = ['|', '/', '-', '\\']
        idx = 0
        while self.is_running():
            print(print_seq[idx % len(print_seq)], end='\r', flush=True)
            idx += 1
            sleep(patience)
            if idx > 5: # Start monitoring after some waiting to let the simulation engine initialize.
                for mod in self.module:
                    if mod.is_running() and monitor.analyse(mod):
                        self.log_line(f"Monitor criterion met for module {mod.run_name}. Cancelling job.")
                        mod.cancel_job()

    def is_running(self) -> bool:
        for mod in self.module:
            if mod.is_running():
                return True
        return False
    
    def is_completed(self) -> bool:
        for mod in self.module:
            if not mod.is_completed():
                return False
        return True

    def save_module(self):
        file_path = os.path.join(self.run_dir, "module.pkl")
        for mod in self.module:
            mod.save_module()
        with open(file_path, 'wb') as f:
            pickle.dump(self, f)
        self.log_line(f"Saved array module to {file_path}")
    
    def load_modules(self):
        for mod in self.module:
            mod.load_module()
    
    @staticmethod
    def load_module(file_path: str):
        with open(file_path, 'rb') as f:
            module = pickle.load(f)
        return module

    

        
   