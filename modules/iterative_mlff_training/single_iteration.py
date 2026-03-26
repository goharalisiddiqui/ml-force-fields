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
from gslibs.utils.common import update_dict_recursive
from modules.utils.monitors import monitor_resolver

DRY_RUN = False

class MLFFTrainingIteration:
    def __init__(self, 
                 input_root: str,
                 system_name: str,
                 run_root: str,
                 iteration_name: str,
                 run_tag: str = "",
                 force_fresh: bool = True,
                 structure_file: str = "",
                 modules: Dict[str, str] = {},
                 replicators: Dict[str, Dict[str, Union[str, int, float]]] = {},
                 monitors: Dict[str, Dict[str, Union[str, int, float]]] = {},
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
            if m != 'mlff' and m not in replicators:
                self.raise_error(f"Replicator for module type '{m}' not specified in replicators dictionary.")
            if not os.path.exists(os.path.join(input_root, system_name, m, modules[m])):
                self.raise_error(f"Input directory for module type '{m}' does not exist.")
        
        run_dir = os.path.join(run_root, iteration_name)
        self.input_root = input_root
        self.system_name = system_name
        self.iter_name = iteration_name
        self.run_dir = run_dir
        self.run_tag = run_tag

        self.run_dirs = {
            "dft": os.path.join(run_dir, "dft"),
            "mlff": os.path.join(run_dir, "mlff"),
            "md": os.path.join(run_dir, "md")
        }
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
        self.replicators = replicators
        self.monitors = monitors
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
        
        self.additional_mlff_training_data = [] # List of additional structures to add to MLFF training (from previous iterations etc.)

        self.setup_execution_script()
        self.change_status("INITIALIZED")
        # FIXME: Check if iteration already exists and load status

    def update_replicators(self, new_replicators: Dict[str, Dict[str, Union[str, int, float]]]):
        for mod in ['dft', 'md']:
            if mod not in new_replicators:
                self.raise_error(f"Replicator for module type '{mod}' not specified in new_replicators dictionary.")
        update_dict_recursive(self.replicators, new_replicators)
    
    def update_monitors(self, new_monitors: Dict[str, Dict[str, Union[str, int, float]]]):
        update_dict_recursive(self.monitors, new_monitors)
        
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
    
    def setup_execution_script(self):
        self.execution_script = OrderedDict()
        # self.execution_script["INITIALIZED"] = self.step_initialize_modules
        self.execution_script["DFT_STARTED"] = self.step_dft_started
        self.execution_script["DFT_FINISHED"] = self.step_dft_finished
        self.execution_script["DFT_COMPLETED"] = self.step_dft_completed
        self.execution_script["DFT_DONE"] = self.step_dft_done
        self.execution_script["MLFF_STARTED"] = self.step_mlff_start
        self.execution_script["MLFF_FINISHED"] = self.step_mlff_finished
        self.execution_script["MLFF_COMPLETED"] = self.step_mlff_completed
        self.execution_script["MD_STARTED"] = self.step_md_start
        self.execution_script["MD_FINISHED"] = self.step_md_finished

    def add_additional_mlff_training_data(self, data_path: str):
        if not os.path.exists(data_path):
            self.raise_error(f"Additional MLFF training data path '{data_path}' does not exist.")
        self.additional_mlff_training_data.append(data_path)

    def change_status(self, new_status: str):
        self.status = new_status
        self.log_line(f"Status changed to {new_status}")

    def log_line(self, message: str):
        print(f"[{type(self).__name__} {self.iter_name}]: {message}")
    
    def raise_error(self, message: str):
        raise ValueError(f"[{type(self).__name__} {self.iter_name}]: {message}")
    
    def save_module(self):
        pk = os.path.join(self.run_dir, "module.pkl")
        shutil.rmtree(pk, ignore_errors=True)
        with open(pk, "wb") as f:
            pickle.dump(self, f)

    @staticmethod
    def load_module(file_path: str, config: Optional[Dict] = {}, force_start_from: Optional[str] = None):
        with open(file_path, "rb") as f:
            module = pickle.load(f)

        # Update config entries if provided
        for key, value in config.items():
            if key in ['input_root', 'system_name', 'run_dir', 'iteration_name',
                       'modules', 'replicators', 'input_filenames',
                       'coordinate_files', 'additional_files', 'external_files',
                       'copy_directories', 'slurm_settings', 'slurm_preambles',
                       'settings', 'verbose', 'output_to_file']:
                setattr(module, key, value)
        
        # If we load a module we need to setup logging again
        if module.output_to_file:
            module.setup_logging()

        # If we want to force start from a specific step
        if force_start_from is not None:
            if force_start_from not in module.execution_script.keys():
                module.raise_error(f"Cannot force to start from step '{force_start_from}' as it is not a valid step.")
            module.change_status(force_start_from)
        
        # Setup execution script in case steps were updated
        module.setup_execution_script()
        return module
    
    ###################################################
    # Here we initilize the drivers of each step
    ###################################################
    def set_dftmodule(self):
        from modules.array_dft import ArrayDFT
        self.mods["dft"] = ArrayDFT(
            system_name=self.system_name,
            run_name=self.iter_name,
            input_filename=self.input_filenames.get("dft"),
            structure_file=os.path.abspath(self.structure_file),
            input_root=self.input_root,
            run_dir=self.run_dirs["dft"],
            module=self.modules["dft"],
            replicator=self.replicators["dft"],
            coordinate_files=self.coordinate_files.get("dft", {}),
            additional_files=self.additional_files.get("dft", []),
            external_files=self.external_files.get("dft", {}),
            copy_directories=self.copy_directories.get("dft", {}),
            slurm_settings=self.slurm_settings.get("dft", {}),
            slurm_preamble=self.slurm_preambles.get("dft", []),
            settings=self.settings.get("dft", {}),
            verbose=self.verbose,
            output_to_file=False,
        )
        
    def set_mlffmodule(self):
        from modules.single_mlff import SingleMLFF
        self.mods["mlff"] = SingleMLFF(
            system_name=self.system_name,
            run_name=self.iter_name,
            run_tag=self.run_tag,
            input_filename=self.input_filenames.get("mlff"),
            input_root=self.input_root,
            run_root=self.run_dirs["mlff"],
            module=self.modules["mlff"],
            coordinate_files=self.coordinate_files.get("mlff", {}),
            additional_files=self.additional_files.get("mlff", []),
            external_files=self.external_files.get("mlff", {}),
            copy_directories=self.copy_directories.get("mlff", {}),
            slurm_settings=self.slurm_settings.get("mlff", {}),
            slurm_preamble=self.slurm_preambles.get("mlff", []),
            settings=self.settings.get("mlff", {}),
            mlff_config=self.mlff_config,
            verbose=self.verbose,
            output_to_file=False,
            subdir_run=False
        )
    
    def set_mdmodule(self):
        from modules.array_md import ArrayMD
        self.mods["md"] = ArrayMD(
            system_name=self.system_name,
            run_name=self.iter_name,
            input_filename=self.input_filenames.get("md"),
            input_root=self.input_root,
            run_dir=self.run_dirs["md"],
            module=self.modules["md"],
            replicator=self.replicators["md"],
            coordinate_files=self.coordinate_files.get("md", {}),
            additional_files=self.additional_files.get("md", []),
            external_files=self.external_files.get("md", {}),
            copy_directories=self.copy_directories.get("md", {}),
            slurm_settings=self.slurm_settings.get("md", {}),
            slurm_preamble=self.slurm_preambles.get("md", []),
            settings=self.settings.get("md", {}),
            verbose=self.verbose,
            output_to_file=False,
        )
    
    ###################################################
    # Here we sequentially define each step of the iteration
    ###################################################

    def step_initialize_modules(self):
        pass

    def step_dft_started(self):
        self.set_dftmodule()
        self.mods["dft"].execute(dry_run = DRY_RUN)
    
    def step_dft_finished(self):
        self.log_line(f"Waiting for DFT calculations...")
        if DRY_RUN:
            return
        self.mods["dft"].wait_for_runs()
        
    def step_dft_completed(self):
        if not DRY_RUN and not self.mods["dft"].is_completed():
            self.raise_error(f"DFT calculations did not complete successfully.")
    
    def step_dft_done(self):
        for dft_replica in self.mods["dft"].module:
            dft_replica.module.write_final_singlepoint(dest="final_structure.xyz", source_structure = "structure.xyz")
    
    def step_mlff_start(self):
        self.set_mlffmodule()
        for additional_data in self.additional_mlff_training_data:
            self.mods["mlff"].add_training_data(additional_data)
        for dft_replica in self.mods["dft"].module:
            self.mods["mlff"].add_training_data(f"{dft_replica.driver_dir}/final_structure.xyz")
        self.mods["mlff"].execute(dry_run=DRY_RUN)
    
    def step_mlff_finished(self):
        self.mods["mlff"].wait_for_run()
    
    def step_mlff_completed(self):
        if not DRY_RUN and not self.mods["mlff"].is_completed():
            self.raise_error(f"MLFF training did not complete successfully.")
    
    def step_md_start(self):
        self.set_mdmodule()
        self.mods["md"].prepare_module()
        ml_model = self.mods["mlff"].module.get_serialized_model_file(complete_check=False)
        for i in range(len(self.mods["md"].module)):
            self.mods["md"].module[i].module.prepend_slurm_command(
                                       f"nequip-compile {ml_model} mlff.nequip.pt2 "
                                       "--device cuda --mode aotinductor "
                                       "--target pair_nequip"
                                       )
            # self.mods["md"].module[i].module.template_input_script({"${MODEL_MLFF}": "mlff.nequip.pt2",
            #                                           "${SEED}": str(random.randint(1, 100))})
        self.mods["md"].execute(dry_run = DRY_RUN)
    
    def step_md_finished(self):
        '''
        Wait for MD calculations to finish, with optional monitoring
        '''
        md_monitor = self.monitors.get("md", None)
        if md_monitor is None:
            for md_replica in self.mods["md"].module:
                md_replica.add_monitor(md_monitor) 
            self.log_line(f"Waiting for MD calculations...")
            if DRY_RUN:
                return
            self.mods["md"].wait_for_runs()
        else:
            monitor_instance = monitor_resolver(md_monitor)
            self.log_line(f"Waiting for MD calculations with monitoring...")
            self.mods["md"].wait_and_monitor_runs(monitor_instance)

    ###################################################
    # Main execution function
    ###################################################
    
    # This is the main execution function
    def execute(self, dry_run: bool = False):
        if not hasattr(self, 'execution_script'):
            self.setup_execution_script()
        if self.status not in ["INITIALIZED"] and self.force_fresh:
            self.raise_error(f"Cannot force fresh run from status {self.status}")
        
        while not self.step(dry_run=dry_run):
            pass
        return True
    
    def step(self, dry_run: bool = False, savemodule: bool = True) -> bool:
        '''
        Execute the next step in the execution script.
        Returns True if the iteration is completed, False otherwise.
        '''
        global DRY_RUN
        DRY_RUN = dry_run
        
        if self.status == "COMPLETED":
            return True
        if not hasattr(self, 'execution_script'):
            self.setup_execution_script()
        if self.status not in list(self.execution_script.keys()) + ["INITIALIZED"]:
            self.raise_error(f"Unknown status {self.status} encountered.")
        
        next_idx = list(self.execution_script.keys()).index(self.status) + 1 if self.status != "INITIALIZED" else 0
        if next_idx >= len(self.execution_script):
            self.change_status("COMPLETED")
            if savemodule:
                self.save_module()
            self.log_line(f"Iteration {self.iter_name} completed.")
            return True

        execution_step = list(self.execution_script.keys())[next_idx]
        stepfunct = self.execution_script[execution_step]
        self.log_line(f"Starting execution of {execution_step}") 
        stepfunct()
        self.change_status(execution_step)
        if savemodule:
            self.save_module()
        
        if self.status == "COMPLETED":
            return True
        return False
    