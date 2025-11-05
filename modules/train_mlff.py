import os 
import shutil
import sys
import subprocess
from typing import List, Dict, Optional

import pathlib

from gslibs.utils.filesystem import backup_move

class TrainMLFF:
    def __init__(self, 
                 system_name: str = None,
                 run_name: str = None, 
                 structures: List[str] = None,
                 input_filename: str = None,
                 module: str = 'nequip',
                 additional_files: List[str] = [],
                 external_files: Dict = {},
                 copy_directories: Dict = {},
                 verbose: bool = False,
                 input_root: str = os.path.join(os.getcwd(), "input"),
                 run_root: str = os.path.join(os.getcwd(), "runs"),
                 settings: Optional[Dict] = {},
                 slurm_settings: Optional[Dict[str, str]] = {},
                 slurm_preamble: Optional[List[str]] = [],
                 mlff_config: Optional[Dict] = {},
                 data_filter: Optional[Dict] = {}
                 ):
        # Check required arguments
        assert not None in [system_name, run_name, input_root, verbose]

        # Check paths
        assert input_root.startswith('/'), f"input root {input_root} must be an absolute path"
        assert run_root.startswith('/'), f"run root {run_root} must be an absolute path"
        assert os.path.exists(input_root), f"Input root {input_root} does not exist."
        assert isinstance(settings, dict), "settings must be a dictionary."
        system_input_dir = os.path.join(input_root, system_name, module)
        assert os.path.exists(system_input_dir), f"Input directory for the system {system_input_dir} not found."

        # Check MLFF engine
        if module not in ['nequip']:
            raise ValueError(f"Execute MLFF: MLFF engine {module} not supported yet.")
        
        if input_filename is None:
            if os.path.exists(os.path.join(system_input_dir, "train.yaml")):
                input_filename = "train.yaml"
            else:
                raise ValueError(f"[{type(self).__name__}]:"
                                 "Input filename must be provided if train.yaml"
                                 " is not present in the system input directory.")
        input_file = os.path.join(system_input_dir, input_filename)
            
        ###################################################
        # Check if all necessary input files are present
        ###################################################
        files = [input_file]
        files.extend([os.path.join(system_input_dir, fn) for fn in additional_files])
        files.extend(list(external_files.values()))
        for file in files:
            if not os.path.exists(file):
                raise ValueError(f"[{type(self).__name__} {run_name}]: Required file {file} not found.")
        
        
        ###################################################
        # Make the run directory
        ###################################################
        run_dir = os.path.join(run_root, run_name)
        if not os.path.exists(run_dir):
            os.makedirs(run_dir)
        
        ###################################################
        # Copy stdout and stderr to a log file
        ###################################################
        log_file = os.path.join(run_dir, f"out.log")
        if os.path.exists(log_file):
            backup_move(log_file)
        pathlib.Path(log_file).touch()
        tee = subprocess.Popen(["tee", log_file], stdin=subprocess.PIPE)
        # Cause tee's stdin to get a copy of our stdin/stdout (as well as that
        # of any child processes we spawn)
        os.dup2(tee.stdin.fileno(), sys.stdout.fileno())
        os.dup2(tee.stdin.fileno(), sys.stderr.fileno())
        
        ###################################################
        # Set class variables
        ###################################################
        self.system_name = system_name
        self.system_input_dir = system_input_dir
        self.input_filename = input_filename
        self.input_file = input_file
        self.run_name = run_name
        self.input_root = input_root
        self.run_root = run_root
        self.run_dir = run_dir
        self.module = module
        self.verbose = verbose
        self.additional_files = additional_files
        self.external_files = external_files
        self.copy_directories = copy_directories
        self.slurm_settings = slurm_settings
        self.slurm_preamble = slurm_preamble
        self.mlff_config = mlff_config
        self.data_filter = data_filter
        self.settings = settings
        self.file_dir = os.path.dirname(os.path.abspath(__file__))
        self.structures = structures

        self.mlff = None

    def execute(self, dry_run: bool = False):
        print(f"[{type(self).__name__} {self.run_name}]: Setting up MLFF engine.")
        self.set_mlffengine()
        print(f"[{type(self).__name__} {self.run_name}]: Starting MLFF training.")
        self.mlff.run(dry_run=dry_run)
    
    def update_config_entries(self):
        # Update config entries based on settings
        self.mlff.config_update({
            'run_name': self.run_name,
            'root_dir': self.run_dir,
        })
        if 'specorder' in self.settings:
            self.mlff.config_update({
                'chemical_symbols': self.settings['specorder']
            })
        if self.mlff_config:
            self.mlff.config_update(self.mlff_config)
    
    def filter_structures(self):
        if self.data_filter:
            print(f"[{type(self).__name__} {self.run_name}]: Filtering training data based on provided criteria.")
            self.mlff.filter_training_data(self.data_filter)

    def set_mlffengine(self):
        self.mlff = None
        if self.module == "nequip":
            from gslibs.drivers.mlmodels.nequip import NequipDriver as MLFFDriver
            
        run_dir = os.path.abspath(os.path.join(self.run_dir, "mlff"))
        mlff = MLFFDriver(input_file=self.input_file,
                            run_name=self.run_name,
                            run_dir=run_dir,
                            verbose=self.verbose,
                            meta=self.settings,
                            slurm_settings=self.slurm_settings,
                            )
        for structure in self.structures:
            if not os.path.exists(structure):
                raise ValueError(f"[{type(self).__name__} {self.run_name}]: Structure file {structure} not found.")
            mlff.add_training_data(structure)
        self.mlff = mlff
        self.add_files()
        self.mlff.append_preamble_lines(self.slurm_preamble)
        self.update_config_entries()
        self.filter_structures()

    def add_files(self):
        for fn, path in self.external_files.items():
            if not os.path.exists(path):
                raise ValueError(f"[{type(self).__name__} {self.run_name}]: External file {path} not found.")
            self.mlff.add_binary_file(source=path, dest=fn)
        for fn, path in self.copy_directories.items():
            if not os.path.exists(path):
                raise ValueError(f"[{type(self).__name__} {self.run_name}]: Copy directory {path} not found.")
            self.mlff.add_copy_directory(source=path, dest=fn)
        for fn in self.additional_files:
            path = os.path.join(self.system_input_dir, fn)
            if not os.path.exists(path):
                raise ValueError(f"[{type(self).__name__} {self.run_name}]: Additional file {fn} at {path} not found.")
            self.mlff.add_binary_file(source=path, dest=fn)