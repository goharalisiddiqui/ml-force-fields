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
from gslibs.utils.coordinates_io import any_to_ase

class SingleBase(ABC):
    def __init__(self, 
                 system_name: str,
                 run_name: str, 
                 input_filename: str,
                 input_root: str,
                 run_root: str,
                 coordinate_files: Dict[str, str] = {},
                 additional_files: List[str] = [],
                 external_files: Dict[str, str] = {},
                 copy_directories: Dict[str, str] = {},
                 slurm_settings: Optional[Dict[str, str]] = {},
                 slurm_preamble: Optional[List[str]] = [],
                 settings: Optional[Dict] = {},
                 verbose: bool = False,
                 output_to_file: bool = True,
                 ):
        assert hasattr(self, 'module_name'), f"{type(self).__name__} must have a module_name attribute."
        ###################################################
        # Check if all necessary inputs are present
        ###################################################
        assert input_root.startswith('/'), "Input root must be an absolute path"
        assert run_root.startswith('/'), "Run root must be an absolute path"
        system_input_dir = os.path.join(input_root, system_name, self.module_type, self.module_name)
        assert os.path.exists(system_input_dir), f"Input directory {system_input_dir} not found."
        
        ###################################################
        # Make the run directory
        ###################################################
        self.run_name = run_name
        run_dir = os.path.join(run_root, run_name)
        if os.path.exists(run_dir):
            self.raise_error(f"Run directory {run_dir} already exists.")
        else:
            os.makedirs(run_dir)

        ###################################################
        # Copy stdout and stderr to a log file
        ###################################################
        if output_to_file:
            self.copy_module_output(run_dir)
        
        ###################################################
        # Set class variables
        ###################################################
        self.file_dir = os.path.dirname(os.path.abspath(__file__))
        self.system_name = system_name
        self.system_input_dir = system_input_dir
        self.input_filename = input_filename
        self.run_dir = run_dir
        self.verbose = verbose
        self.coordinate_files = coordinate_files
        self.additional_files = additional_files
        self.external_files = external_files
        self.copy_directories = copy_directories
        self.slurm_settings = slurm_settings
        self.slurm_preamble = slurm_preamble
        self.settings = settings
        self.modules = None
    
    def copy_module_output(self, run_dir: str):
        if not os.path.exists(run_dir):
            os.makedirs(run_dir)
        log_file = os.path.join(run_dir, f"{type(self).__name__}.log")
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
        structure = any_to_ase(structure_file)
        if len(structure) != 1:
            self.raise_error(f"More than one structure found in {structure_file}")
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
            cell = np.array([[x, 0, 0], [0, y, 0], [0, 0, z]]).astype(float)
        self.settings["cell"] = cell
    
    def perform_module_setup(self):
        if self.module is None:
            self.raise_error("Module not prepared. Call prepare_module().")
        self.module.slurm_settings.update(self.slurm_settings)
        self.module.slurm_preamble.extend(self.slurm_preamble)
        for dest, source in self.coordinate_files.items():
            self.module.add_coordinate_file(source, dest)
        for file in self.additional_files:
            self.module.add_additional_file(file)
        for dest, source in self.external_files.items():
            self.module.add_external_file(source, dest)
        for dest, source in self.copy_directories.items():
            self.module.add_copy_directory(source, dest)

    def execute(self, dry_run: bool = False):
        if not hasattr(self, "module") or self.module is None:
            self.prepare_module()
        self.module.run(dry_run=dry_run)
        self.log_line("Slurm job submitted.")
    
    @abstractmethod
    def prepare_module(self):
        pass
