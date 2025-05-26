import os 
from typing import List, Dict
import sys
import subprocess

from snemlff.utils.filesystem import *
from snemlff.utils.io import *

class SingleMLFF:
    def __init__(self, system_name: str,
                 run_name: str, 
                 structures: List[str],
                 input_root: str = os.path.join(os.getcwd(), "input"),
                 run_root: str = os.path.join(os.getcwd(), "runs"),
                 module: str = 'nequip',
                 verbose: bool = False,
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
        
        if input_filename is None:
            if module == "nequip":
                input_filename = "training_template_nequip.yaml"
            elif module == "allegro":
                input_filename = "training_template_allegro.yaml"
            elif module == "mace":
                input_filename = "training_template_mace.yaml"
            elif module == "mace_mp0":
                input_filename = "training_template_mace_mp0.yaml"
            else:
                raise ValueError(f"Single MLFF: MLFF engine {self.module} not supported yet.")
        
        ###################################################
        # Check if all necessary input files are present
        ###################################################
        input_files = [input_filename]
        check = [os.path.exists(os.path.join(system_input_dir, file)) for file in input_files]
        assert all(check), f"Single MLFF: Missing input files {[a for a in input_files if check[input_files.index(a)] == False]}"
        
        ###################################################
        # Make the run directory
        ###################################################
        if not os.path.exists(run_root):
            os.makedirs(run_root)
        run_dir = os.path.join(run_root, run_name)
        
        ###################################################
        # Copy stdout and stderr to a log file
        ###################################################
        log_file = os.path.join(run_dir, f"singlemlff.log")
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
            raise ValueError(f"Single MLFF: Run directory {run_dir} already exists.")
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
        self.mlff = None
        self.file_dir = os.path.dirname(os.path.abspath(__file__))
        self.structures = structures

    def execute(self, slurm_settings: Dict = None):
        self.set_mlffengine(self.module)
        if slurm_settings is not None:
            for k in slurm_settings.keys():
                if k in self.mlff.slurm_settings.keys():
                    self.mlff.slurm_settings[k] = slurm_settings[k]
        self.mlff.run(dry_run=False)
        print(f"Single MLFF {self.run_name}: MLFF training started.")
    
    def set_mlffengine(self, mlff_name = 'nequip'):
        self.mlff = None
        if mlff_name == "nequip" or mlff_name == "allegro":
            from snemlff.drivers.mlmodels.nequip import nequip_driver
            
            base_config = os.path.abspath(os.path.join(self.system_input_dir, self.input_filename))
            run_dir = os.path.abspath(os.path.join(self.run_dir, "mlff"))
            mlff = nequip_driver(input_file = base_config,
                                    run_name=self.run_name,
                                    run_dir=run_dir,
                                    verbose=self.verbose,
                                    meta=self.meta)
            for structure in self.structures:
                mlff.add_training_data(structure)
                
            self.mlff = mlff
        elif mlff_name == "mace" or mlff_name == "mace_mp0":
            from mlmodels.mace import mace_driver
            
            base_config = os.path.abspath(os.path.join(self.system_input_dir, self.input_filename))
            run_dir = os.path.abspath(os.path.join(self.run_dir, "mlff"))
            mlff = mace_driver(input_file = base_config,
                                    run_name=self.run_name,
                                    run_dir=run_dir,
                                    verbose=self.verbose,
                                    meta=self.meta)
            for structure in self.structures:
                mlff.add_training_data(structure)
        
            self.mlff = mlff
        else:
            raise ValueError(f"Single MLFF {self.run_name}: MLFF engine {mlff_name} not supported yet.")
        
