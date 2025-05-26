import os 
import os 
import pandas as pd
import numpy as np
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

class EvaluateMLFF:
    def __init__(self, system_name: str,
                 run_name: str, 
                 structures: List[str],
                 identifiers: List[str],
                 training_dir: str,
                 input_root: str = os.path.dirname(os.path.dirname(__file__)) + "/input",
                 run_root: str = os.path.dirname(os.path.dirname(__file__)) + "/runs",
                 module: str = 'nequip',
                 verbose: bool = False,
                 additional_files: List[str] = [],
                 external_files: Dict = {},
                 input_filename: str = None,
                 meta = {}):
        assert not None in [system_name, run_name, input_root, training_dir, verbose]
        assert input_root.startswith('/'), "input root must be an absolute path"
        assert run_root.startswith('/'), "run root must be an absolute path"
        assert training_dir.startswith('/'), "Training directory must be an absolute path"
        assert os.path.exists(input_root), "Input root does not exist."
        assert os.path.exists(training_dir), "Training directory does not exist."
        system_input_dir = os.path.join(input_root, system_name)
        assert os.path.exists(system_input_dir), f"Input for the system {system_name} not found."
        assert isinstance(meta, dict), "meta must be a dictionary."
        
        if input_filename is None:
            if module == "nequip":
                input_filename = "evaluation_template_nequip.yaml"
            elif module == "allegro":
                input_filename = "evaluation_template_allegro.yaml"
            elif module == "mace_mp":
                input_filename = "evaluation_template_mace.yaml"
            else:
                raise ValueError(f"Single MLFF: MLFF engine {self.module} not supported yet.")
            
        ###################################################
        # Check if all necessary input files are present
        ###################################################
        input_files = [input_filename]
        check = [os.path.exists(os.path.join(system_input_dir, file)) for file in input_files]
        assert all(check), f"Execute MLFF: Missing input files {[a for a in input_files if check[input_files.index(a)] == False]}"
        
        ###################################################
        # Make the run directory
        ###################################################
        if not os.path.exists(run_root):
            os.makedirs(run_root)
        run_dir = os.path.join(run_root, run_name)
        
        ###################################################
        # Copy stdout and stderr to a log file
        ###################################################
        log_file = os.path.join(run_dir, f"executemlff.log")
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
            raise ValueError(f"Execute MLFF: Run directory {run_dir} already exists.")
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
        self.training_dir = training_dir
        self.module = module
        self.verbose = verbose
        self.additional_files = additional_files
        self.external_files = external_files
        self.meta = meta
        self.mlff = None
        self.file_dir = os.path.dirname(os.path.abspath(__file__))
        self.structures = structures
        self.identifiers = identifiers
        
        
        
    @staticmethod
    def wait_for_runs(runs):
        for run in runs:
            while run.is_job_running():
                sleep(5)

    def execute(self):
        self.set_mlffengine(self.module)
        self.mlff.evaluate(dry_run=False)
        print(f"Execute MLFF {self.run_name}: MLFF evaluation started.")
        print(f"Execute MLFF {self.run_name}: Waiting for MLFF evaluation to complete.")
        self.wait_for_runs([self.mlff])
        print(f"Execute MLFF {self.run_name}: MLFF evaluation completed.")
        sleep(5) # Wait for the files to be written
        self.compile_results()
        print(f"Execute MLFF {self.run_name}: Results compiled.")
        
    
    def set_mlffengine(self, mlff_name = 'nequip'):
        self.mlff = None
        if mlff_name == "nequip":
            from mlmodels.nequip import nequip_driver
            
            base_config = os.path.abspath(os.path.join(self.system_input_dir, self.input_filename))
            run_dir = os.path.abspath(os.path.join(self.run_dir, "mlff"))
            mlff = nequip_driver(input_file = base_config,
                                    run_name=self.run_name,
                                    run_dir=run_dir,
                                    verbose=self.verbose,
                                    meta=self.meta)
            mlff.input_filename = 'eval_config.yaml'
            for structure in self.structures:
                mlff.add_eval_data(structure)
                
            mlff.set_evaluation_dir(self.training_dir)
            self.mlff = mlff
        elif mlff_name == "mace_mp":
            from mlmodels.mace import mace_driver
            
            base_config = os.path.abspath(os.path.join(self.system_input_dir, self.input_filename))
            run_dir = os.path.abspath(os.path.join(self.run_dir, "mlff"))
            mlff = mace_driver(input_file = base_config,
                                    run_name=self.run_name,
                                    run_dir=run_dir,
                                    verbose=self.verbose,
                                    meta=self.meta)
            mlff.input_filename = 'dummy_config.yaml'
            mlff.add_aux_file("/mnt/projects/sne/Gohar/5.PROJECT_ML_Potentials_for_MOFs/mlff_framework/short_scripts/evaluate_foundational_mace.py", "script.py")
            for structure in self.structures:
                mlff.add_eval_data(structure)
                
            mlff.set_evaluation_dir(self.training_dir) # Just fake to be compatible with the modules
            mlff.evaluate_commands = ["srun python script.py"]
            mlff.slurm_settings["partition"] = "wom"
            self.mlff = mlff
        else:
            
            raise ValueError(f"Execute MLFF {self.run_name}: MLFF engine {mlff_name} not supported yet.")
        
    def compile_results(self):
        results_file = os.path.join(self.run_dir, "mlff", "eval_output.xyz")
        assert os.path.exists(results_file), f"Execute MLFF {self.run_name}: Results file {results_file} not found."
        data = xyz_to_ase(results_file)
        
        assert len(data) == len(self.structures), f"Execute MLFF {self.run_name}: Number of structures in the results file {len(data)} does not match the number of structures {len(self.structures)}."
        
        # structue_names = [os.path.basename(structure).split('.')[0] for structure in self.structures]
        # structue_names = np.array(structue_names)
        
        structue_names = np.array(self.identifiers)
        
        energies = [data[i].get_potential_energy() for i in range(len(data))]
        energies = np.array(energies)
        
        energies *= 23.06 # eV to kcal/mol

        energies -= energies.min()
        
        sort_order = np.argsort(structue_names)
        structue_names = structue_names[sort_order]
        energies = energies[sort_order]
        
        
        df = pd.DataFrame(columns=('name', 'energy(kcal/mol)'))
        for i, structure in enumerate(structue_names):
            df.loc[i] = [structure, energies[i]]
        df.to_csv(os.path.join(self.run_dir, "mlff", "results.csv"))
        print(f"Execute MLFF {self.run_name}: Results written to {os.path.join(self.run_dir, 'mlff', 'results.csv')}")
        
        
        
        