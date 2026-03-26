import sys
import os 
import shutil
import pathlib
import subprocess
import random
from time import sleep
import pickle
from typing import List, Dict, Optional, Union
from collections import OrderedDict
import warnings

from gslibs.utils.filesystem import backup_move
from mlff_framework.modules.utils.monitors import monitor_resolver
from modules.iterative_mlff_training.single_iteration import MLFFTrainingIteration

DRY_RUN = False

class MLFFTraining:
    def __init__(self, 
                 input_root: str,
                 system_name: str,
                 run_root: str,
                 run_name: str,
                 force_fresh: bool = True,
                 structure_file: str = "",
                 modules: Dict[str, str] = {},
                 num_iterations: int = 1,
                 num_replicas: int = 3,
                 input_filenames: Dict[str, str] = {},
                 coordinate_files: Dict[str, Dict[str, str]] = {},
                 additional_files: Dict[str, List[str]] = {},
                 external_files: Dict[str, Dict[str, str]] = {},
                 copy_directories: Dict[str, Dict[str, str]] = {},
                 slurm_settings: Optional[Dict[str, Dict[str, str]]] = {},
                 slurm_preambles: Optional[Dict[str, List[str]]] = {},
                 mlff_config: Optional[Dict] = {},
                 settings: Optional[Dict] = {},
                 verbose: bool = False,
                 output_to_file: bool = True,
                ):
        # Sanity checks
        for m in ['dft', 'mlff', 'md']:
            if m not in modules:
                self.raise_error(f"Module type '{m}' not specified in modules dictionary.")
            if m not in input_filenames:
                self.raise_error(f"Input filename for module type '{m}' not specified in input_filenames dictionary.")
            if not os.path.exists(os.path.join(input_root, system_name, m, modules[m], input_filenames[m])):
                self.raise_error(f"Input file {input_filenames[m]} for module type '{m}' does not exist.")
            if not os.path.exists(os.path.join(input_root, system_name, m, modules[m])):
                self.raise_error(f"Input directory for module type '{m}' does not exist.")
        
        run_dir = os.path.join(run_root, run_name)
        self.input_root = input_root
        self.system_name = system_name
        self.run_name = run_name
        self.run_dir = run_dir

        self.input_dirs = {
            "dft": os.path.join(input_root, system_name, "dft", modules["dft"]),
            "mlff": os.path.join(input_root, system_name, "mlff", modules["mlff"]),
            "md": os.path.join(input_root, system_name, "md", modules["md"])
        }

        self.mods = {
            "dft": [],
            "mlff": None,
            "md": []
        }

        if not os.path.exists(run_dir):
            os.makedirs(run_dir)
        if output_to_file:
            self.setup_logging()
            

        self.verbose = verbose
        self.file_dir = os.path.dirname(__file__)

        self.modules = modules
        self.num_replicas = num_replicas
        self.num_iterations = num_iterations
        self.structure_file = structure_file
        self.input_filenames = input_filenames
        self.coordinate_files = coordinate_files
        self.additional_files = additional_files
        self.external_files = external_files
        self.copy_directories = copy_directories
        self.slurm_settings = slurm_settings
        self.slurm_preambles = slurm_preambles
        self.mlff_config = mlff_config
        self.settings = settings
        self.force_fresh = force_fresh
        self.output_to_file = output_to_file

        self.change_status("INITIALIZED")
        # FIXME: Check if iteration already exists and load status

    def setup_logging(self):
        log_file = os.path.join(self.run_dir, f"{type(self).__name__}.log")
        if os.path.exists(log_file):
            backup_move(log_file)
        pathlib.Path(log_file).touch()
        tee = subprocess.Popen(["tee", log_file], stdin=subprocess.PIPE)
        # Cause tee's stdin to get a copy of our stdin/stdout (as well as that
        # of any child processes we spawn)
        os.dup2(tee.stdin.fileno(), sys.stdout.fileno())
        os.dup2(tee.stdin.fileno(), sys.stderr.fileno())
    
    def change_status(self, new_status: str):
        self.status = new_status
        self.log_line(f"Status changed to {new_status}")

    def log_line(self, message: str):
        print(f"[{type(self).__name__} {self.run_name}]: {message}")
    
    def raise_error(self, message: str):
        raise ValueError(f"[{type(self).__name__} {self.run_name}]: {message}")
    
    def save_module(self):
        pk = os.path.join(self.run_dir, "module.pkl")
        shutil.rmtree(pk, ignore_errors=True)
        with open(pk, "wb") as f:
            pickle.dump(self, f)

    @staticmethod
    def load_module(file_path: str, config: Optional[Dict] = {}, force_start_last_iteration_from: Optional[str] = None):
        with open(file_path, "rb") as f:
            module = pickle.load(f)

        # Update config entries if provided
        for key, value in config.items():
            if key in ['input_root', 'system_name', 'run_dir', 'run_name',
                       'num_iterations', 'num_replicas', 'structure_file',
                       'modules', 'input_filenames', 'coordinate_files', 
                       'additional_files', 'external_files',
                       'copy_directories', 'slurm_settings', 'slurm_preambles',
                       'settings', 'verbose', 'output_to_file']:
                setattr(module, key, value)
        
        # If we load a module we need to setup logging again
        if module.output_to_file:
            module.setup_logging()
        
        # We check if the iteration directopries exist, if not we remove the iterations
        iteration_idxs_to_remove = []
        for ind, it in enumerate(module.iterations):
            iter_dir = it.run_dir
            if not os.path.exists(iter_dir):
                module.log_line(f"Iteration directory {iter_dir} does not exist. Removing iteration {it.iter_name}.")
                iteration_idxs_to_remove.append(ind)
        for ind in iteration_idxs_to_remove:
            del module.iterations[ind]

        # Setup execution script in case steps were updated
        if hasattr(module, 'iterations') and len(module.iterations) > 0:
            module.iterations[-1].setup_execution_script()
    
        # If we want to force start from a specific step
        if force_start_last_iteration_from is not None:
            if not hasattr(module, 'iterations') or len(module.iterations) == 0:
                module.raise_error("Cannot force to start from a specific step as no previous iteration exists.")
            if force_start_last_iteration_from not in list(module.iterations[-1].execution_script.keys()) + ["INITIALIZED"]:
                module.raise_error(f"Cannot force to start from step '{force_start_last_iteration_from}' as it is not a valid step.")
            module.iterations[-1].change_status(force_start_last_iteration_from)
        return module

    def create_iteration(self, 
                         iteration_name: str, 
                         replicators: Dict[str, int], 
                         monitors: Dict[str, int]
                        ) -> MLFFTrainingIteration:
        return MLFFTrainingIteration(
            input_root=self.input_root,
            system_name=self.system_name,
            run_root=self.run_dir,
            iteration_name=iteration_name,
            run_tag=f"{self.system_name}_{self.run_name}_{iteration_name}",
            force_fresh=self.force_fresh,
            structure_file=self.structure_file,
            modules=self.modules,
            replicators=replicators,
            monitors=monitors,
            input_filenames=self.input_filenames,
            coordinate_files=self.coordinate_files,
            additional_files=self.additional_files,
            external_files=self.external_files,
            copy_directories=self.copy_directories,
            slurm_settings=self.slurm_settings,
            slurm_preambles=self.slurm_preambles,
            mlff_config=self.mlff_config,
            settings=self.settings,
            verbose=self.verbose,
            output_to_file=False,
        )
        
    def get_md_replicator(self, iteration_index: int) -> Dict[str, Union[str, int]]:
        return {
            "type": "identity",
            "n_replicas": self.num_replicas
        }
    
    def get_dft_replicator(self, iteration_index: int) -> Dict[str, Union[str, int]]:
        if iteration_index == 0:
            return {
                "type": "random_structure_perturbation",
                "n_replicas": self.num_replicas,
                "perturbation_amplitude": 0.1
            }
        else:
            return {
                "type": "md_fail_criterion",
                "md_array_module": self.iterations[iteration_index-1].mods["md"],
                "monitor": monitor_resolver(self.get_md_monitor(iteration_index-1)),
                "trajectory_filename": "system.xyz", # Trajectory file produced by MD
                "structure_filename": "structure.xyz", # Structure file to be used for DFT
            }
    
    def get_md_monitor(self, iteration_index: int) -> Dict[str, Union[str, int]]:
        return {
            "type": "colvar_monitor",
            "threshold": 0.5,
            "criterion_type": "max",
            "column_name": "rmsd",
            "plumed_filename": "COLVAR.fixed"
        }
    
    def get_dft_monitor(self, iteration_index: int) -> Dict[str, Union[str, int]]:
        return {
            # No monitor for now
        }
    
    ###################################################
    # Main execution function
    ###################################################
    def execute(self, dry_run: bool = False):
        global DRY_RUN
        DRY_RUN = dry_run
        if hasattr(self, 'iterations') and len(self.iterations) > 0:
            if len(self.iterations) > self.num_iterations:
                self.raise_error("Number of existing iterations exceeds the specified num_iterations.")
            self.log_line(f"Found {len(self.iterations)} existing iterations.")
            if self.iterations[-1].status != "COMPLETED":
                self.log_line(f"Last iteration not completed. Status: {self.iterations[-1].status}. Resuming...")
                self.save_module()
                self.iterations[-1].update_replicators({
                    "md": self.get_md_replicator(len(self.iterations)-1),
                    "dft": self.get_dft_replicator(len(self.iterations)-1)
                })
                self.iterations[-1].update_monitors({
                    "md": self.get_md_monitor(len(self.iterations)-1),
                    "dft": self.get_dft_monitor(len(self.iterations)-1)
                })
                while not self.iterations[-1].step(dry_run=dry_run, savemodule=False):
                    self.save_module()
            self.log_line("All iterations completed.")
            n_completed_iterations = len(self.iterations)
        else:
            n_completed_iterations = 0
            self.iterations = []

        while n_completed_iterations < self.num_iterations:
            iter_name = f"iteration_{n_completed_iterations+1}"
            self.log_line(f"Starting iteration {iter_name}...")
            replicators = {
                "md": self.get_md_replicator(n_completed_iterations),
                "dft": self.get_dft_replicator(n_completed_iterations)
            }
            monitors = {
                "md": self.get_md_monitor(n_completed_iterations),
                "dft": self.get_dft_monitor(n_completed_iterations)
            }
            
            self.log_line(f"Initializing iteration {iter_name}...")
            iteration = self.create_iteration(iter_name, replicators=replicators, monitors=monitors)
            
            # Add additional MLFF training data from previous iterations
            for i in range(n_completed_iterations):
                for dft_replica in self.iterations[i].mods["dft"].module:
                    iteration.add_additional_mlff_training_data(f"{dft_replica.driver_dir}/final_structure.xyz")
            
            self.iterations.append(iteration)
            self.save_module()
            while not iteration.step(dry_run=dry_run, savemodule=False):
                self.save_module()
            n_completed_iterations += 1
            self.log_line(f"Iteration {iter_name} completed.")

        self.log_line("All iterations completed.")
    