import pathlib
import sys
import os 
import shutil
import subprocess
import random
from time import sleep
import pickle
from typing import List, Dict, Optional
from collections import OrderedDict
import warnings

import numpy as np

from abc import ABC, abstractmethod
from gslibs.utils.filesystem import backup_move
from gslibs.utils.coordinates_io import calculate_cell_from_structure

class SingleBase(ABC):
    def __init__(self, 
                 system_name: str,
                 run_name: str, 
                 input_filename: str,
                 input_root: str,
                 run_root: str,
                 run_tag: str = "",
                 coordinate_files: Dict[str, str] = {},
                 additional_files: List[str] = [],
                 external_files: Dict[str, str] = {},
                 copy_directories: Dict[str, str] = {},
                 slurm_settings: Optional[Dict[str, str]] = {},
                 slurm_preamble: Optional[List[str]] = [],
                 settings: Optional[Dict] = {},
                 extra_precommands: List[str] = [],
                 extra_postcommands: List[str] = [],
                 verbose: bool = False,
                 output_to_file: bool = True,
                 subdir_run: bool = True
                 ):
        assert hasattr(self, 'module_name'), f"{type(self).__name__} must have a module_name attribute."
        assert hasattr(self, 'module_type'), f"{type(self).__name__} must have a module_type attribute."
        ###################################################
        # Check if all necessary inputs are present
        ###################################################
        assert input_root.startswith('/'), "Input root must be an absolute path"
        assert run_root.startswith('/'), "Run root must be an absolute path"
        system_input_dir = os.path.join(input_root, system_name, self.module_type.split("_")[0], self.module_name)
        assert os.path.exists(system_input_dir), f"Input directory {system_input_dir} not found."
        
        ###################################################
        # Set class variables
        ###################################################
        self.file_dir = os.path.dirname(os.path.abspath(__file__))
        self.system_name = system_name
        self.run_root = run_root
        self.run_name = run_name
        self.run_tag = run_tag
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
        self.module = None
        self.output_to_file = output_to_file

        ###################################################
        # Make the run directory
        ###################################################
        if subdir_run:
            self.run_dir = os.path.join(self.run_root, self.run_name)
        else:
            self.run_dir = self.run_root
        self.create_run_dir()

        ###################################################
        # Copy stdout and stderr to a log file
        ###################################################
        if output_to_file:
            self.copy_module_output()
    
    def reinitialize_module(self):
        self.module = None
        self.create_run_dir()
        if self.output_to_file:
            self.copy_module_output()
    
    def create_run_dir(self):
        if os.path.exists(self.run_dir):
            self.raise_error(f"Run directory {self.run_dir} already exists.")
        else:
            os.makedirs(self.run_dir)
        self.driver_dir = os.path.join(self.run_dir, self.module_name)
    
    def copy_module_output(self):
        log_file = os.path.join(self.run_dir, f"{type(self).__name__}.log")
        if os.path.exists(log_file):
            backup_move(log_file)
        pathlib.Path(log_file).touch()
        tee = subprocess.Popen(["tee", log_file], stdin=subprocess.PIPE)
        # Cause tee's stdin to get a copy of our stdin/stdout (as well as that
        # of any child processes we spawn)
        os.dup2(tee.stdin.fileno(), sys.stdout.fileno())
        os.dup2(tee.stdin.fileno(), sys.stderr.fileno())
    
    def log_line(self, message: str):
        print(f"[{type(self).__name__} {self.run_name}]: {message}")
    
    def raise_error(self, message: str):
        raise ValueError(f"[{type(self).__name__} {self.run_name}]: {message}")

    def collect_cell_info(self, structure_file: str):
        self.settings["cell"] = calculate_cell_from_structure(structure_file)
    
    def perform_module_setup(self):
        if self.module is None:
            self.raise_error("Module not prepared. Call prepare_module().")
        self.module.slurm_settings.update(self.slurm_settings)
        self.module.slurm_preamble.extend(self.slurm_preamble)
        for dest, source in self.coordinate_files.items():
            if not os.path.exists(source):
                self.raise_error(f"Coordinate file {source} not found.")
            self.module.add_coordinates_file(source, dest)
        for file in self.additional_files:
            if not os.path.exists(os.path.join(self.system_input_dir, file)):
                self.raise_error(f"Additional file {file} not found in system input directory.")
            self.module.add_additional_file(file)
        for dest, source in self.external_files.items():
            if not os.path.exists(source):
                self.raise_error(f"External file {source} not found.")
            self.module.add_external_file(source, dest)
        for dest, source in self.copy_directories.items():
            if not os.path.exists(source):
                self.raise_error(f"Copy directory {source} not found.")
            self.module.add_copy_directory(source, dest)
        for command in reversed(self.extra_precommands):
            self.module.prepend_slurm_command(command)
        for command in self.extra_postcommands:
            self.module.append_slurm_command(command)

    def execute(self, dry_run: bool = False):
        if not hasattr(self, "module") or self.module is None:
            self.prepare_module()
        self.module.run(dry_run=dry_run)
        self.log_line("Slurm job submitted.")
    
    def is_running(self):
        return self.module.is_running()

    def cancel_job(self):
        self.module.slurm_job.cancel_job()

    def is_completed(self):
        return self.module.is_completed()
    
    def wait_for_run(self, patience: int = 1):
        print_seq = ['|', '/', '-', '\\']
        idx = 0
        self.log_line(f"Waiting for job {self.module.slurm_job.job_id} to complete...")
        while self.is_running():
            print(print_seq[idx % len(print_seq)], end='\r', flush=True)
            idx += 1
            sleep(patience)
    
    def save_module(self):
        file_path = os.path.join(self.run_dir, "module.pkl")
        with open(file_path, 'wb') as f:
            pickle.dump(self.module, f)
        self.log_line(f"Saved module to {file_path}")
    
    @staticmethod
    def load_module(self, file_path: str):
        with open(file_path, 'rb') as f:
            mod = pickle.load(f)
        return mod
    
    @abstractmethod
    def prepare_module(self):
        pass
