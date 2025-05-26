import os 
from time import sleep
import random
import shutil
from fs import *
import pickle
from typing import List
import sys
import subprocess
from io_coordinates import *
from collections import OrderedDict
import http.client, urllib
import warnings

from dftengines.cp2k import cp2k_driver
from mlmodels.nequip import nequip_driver
from mlmodels.mlcolvar import MLcolvar_driver
from colvarengines.fixedcolvar import FixedColvar_driver
from mdengines.lammps import lammps_driver


DRY_RUN = False

ALLMODULES = {
    "cp2k": cp2k_driver,
    "nequip": nequip_driver,
    "ce": MLcolvar_driver,
    "fixed": FixedColvar_driver,
    "lammps": lammps_driver
    }

class ActiveLearning:
    def __init__(self, system_name: str,
                 run_name: str, 
                 max_iterations: int, 
                 input_root: str = os.path.dirname(os.path.dirname(__file__)) + "/input",
                 run_root: str = os.path.dirname(os.path.dirname(__file__)) + "/runs",
                 force_fresh = True,
                 base_mlff: str = None,
                 modules: List[str] = ['cp2k', 'nequip', 'ce', 'lammps'],
                 verbose: bool = False,
                 push_notification_credentials_file: str = None,
                 settings = {}):
        
        ###################################################
        # Check if all necessary inputs are present
        ###################################################
        assert not None in [system_name, run_name, max_iterations, input_root, verbose]
        assert input_root.startswith('/'), "input root must be an absolute path"
        assert run_root, "run root must be a non-empty string"
        system_input_dir = os.path.join(input_root, system_name)
        assert os.path.exists(system_input_dir), "Input for the system {system_name} not found."
        if base_mlff is not None:
            assert base_mlff.startswith('/'), "base_mlff must be an absolute path"
            assert os.path.exists(base_mlff), f"Base MLFF folder {base_mlff} not found."
        
        ###################################################
        # Check if all necessary input files are present
        ###################################################
        input_files = ["relaxed_structure.pdb", "cp2k.in", "training_template.yaml", "plumed.dat", "lammps.in"]
        check = [os.path.exists(os.path.join(system_input_dir, file)) for file in input_files]
        assert all(check), f"Active Learning: Missing input files {[a for a in input_files if check[input_files.index(a)] == False]}"
        
        ###################################################
        # Make the run directory
        ###################################################
        if not os.path.exists(run_root):
            os.makedirs(run_root)
        run_dir = os.path.join(run_root, run_name)
        
        ###################################################
        # Copy stdout and stderr to a log file
        ###################################################
        log_file = os.path.join(run_dir, f"alc.log")
        if os.path.exists(log_file) and not force_fresh:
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
            if force_fresh:
                backup_move(run_dir)
                print(f"Active Learning: Backed up existing run directory {run_dir}") if verbose else None
                os.makedirs(run_dir)
            else:
                print(f"Active Learning: Checking valid almodule pickled from previous run.") if verbose else None
                i = 1
                while os.path.exists(os.path.join(run_dir, f"iter{i}/almodule.pkl")):
                    i += 1
                print(f"Active Learning: Found {i - 1} valid iterations from previous run. Backing up the rest") if verbose else None
                while os.path.exists(os.path.join(run_dir + f"iter{i}")):
                    backup_move(os.path.join(run_dir + f"iter{i}"))
                    i += 1
        else:
            os.makedirs(run_dir)
            
        ###################################################
        # Set class variables
        ###################################################
        self.system_name = system_name
        self.system_input_dir = system_input_dir
        self.run_name = run_name
        self.input_root = input_root
        self.run_root = run_root
        self.run_dir = run_dir
        self.modules = modules
        self.max_iterations = max_iterations
        self.force_fresh = force_fresh
        self.verbose = verbose
        self.meta = {}
        self.al_iterations = []
        self.base_mlff = base_mlff
        

        ###################################################
        # Collect meta data about the structure
        ###################################################
        structure = pdb_to_ase(os.path.join(system_input_dir, "relaxed_structure.pdb"))
        if len(structure) != 1:
            raise ValueError(f"Active Learning: More than one structure found in relaxed_structure.pdb")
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
        for key, value in settings.items():
            self.meta[key] = value
        if "cp2k_EPS_SCF" not in self.meta:
            self.meta["cp2k_EPS_SCF"] = 1.0E-6
        if "metad" not in self.meta:
            self.meta["metad"] = False
        if "n_replicas" not in self.meta:
            self.meta["n_replicas"] = 30
        if "specorder" not in self.meta:
            ValueError(f"Active Learning: specorder not set in settings.")
        if "md_fail_check" not in self.meta:
            ValueError(f"Active Learning: md_fail_check not set in settings.")
        if "md_fail_frame_check" not in self.meta:
            ValueError(f"Active Learning: md_fail_frame_check not set in settings.")
             
        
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
                print("Active Learning: Push notifications enabled.") if verbose else None
            else:
                print("Active Learning: Credentials file for push notifications present but unuseable.") if verbose else None
        else:
            print("Active Learning: Could not get credentials for push notification.") if verbose else None  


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
    
    def log_line(self, line):
        entity_name = f"Active learning"
        print(f"{entity_name} {self.run_name}: {line}") if self.verbose else None

    def execute(self):
        for it in range(1, self.max_iterations + 1):
            try:
                iter_name = f"iter{it}"
                iteration = ActiveLearningMLFFIteration(self.system_input_dir, 
                                                        self.run_dir, 
                                                        iter_name, 
                                                        force_fresh=self.force_fresh, 
                                                        verbose=self.verbose, 
                                                        meta=self.meta)
                # if it == 2:
                #     iteration.status = "DFT_COMPLETED"
                #     iteration.set_mlengine(self.modules[1],
                #                            previous_iter=self.al_iterations[-1] if len(self.al_iterations) > 0 else None)
                #     iteration.set_colvarengine(self.modules[2])
                    # iteration.set_mdengine(self.modules[3], 
                    #                        replicas=self.meta["n_replicas"])
                    
                if iteration.status not in ["INITIALIZED"]:
                    self.log_line(f"Iteration {it} found in status: {iteration.status}. Performing sanity check...") 
                    if len(iteration.dft) != self.meta["n_replicas"]:
                        raise ValueError(f"Active Learning {iter_name}: Number of DFT replicas in loaded iteration {len(iteration.dft)} does not match number of replicas {self.meta['n_replicas']}")
                    if iteration.mlff is None:
                        raise ValueError(f"Active Learning {iter_name}: MLFF engine not set in loaded iteration.")
                    if len(iteration.md) != self.meta["n_replicas"]:
                        raise ValueError(f"Active Learning {iter_name}: Number of MD replicas in loaded iteration {len(iteration.md)} does not match number of replicas {self.meta['n_replicas']}")
                    if iteration.run_name != self.run_name:
                        self.log_line(f"{iter_name}: Run name in loaded iteration {iteration.run_name} does not match current run name {self.run_name}.") 
                        self.log_line(f"{iter_name}: Overwriting run name in loaded iteration.") 
                        iteration.run_name = self.run_name
                    self.log_line(f"{iter_name}: Sanity check passed.") 
                    if iteration.status == "COMPLETED":
                        self.al_iterations.append(iteration)
                        self.log_line(f"{iter_name}: Iteration already completed.") 
                        continue
                    if iteration.metad_engine is None and self.meta["metad"] == True:
                        raise ValueError(f"Active Learning {iter_name}: COLVAR engine not set in loaded iteration but metad is True.")
                    self.log_line(f"Iteration {it} loaded in an incomplete status {iteration.status}. Resuming...") 
                    ## Here we can change the status of a loaded iteration to start from a desired step
                    # iteration.dft[-1].slurm_job.job_id = "98344"
                    # iteration.dft[-1].status = "COMPLETED"
                    if it > 1:
                        self.base_mlff = None
                else:
                    iteration.set_dftengine(self.modules[0], 
                                            replicas=self.meta["n_replicas"], 
                                            previous_iter=self.al_iterations[-1] if len(self.al_iterations) > 0 else None)
                    iteration.set_mlengine(self.modules[1],
                                        previous_iter=self.al_iterations[-1] if len(self.al_iterations) > 0 else None,
                                        base_train_data=os.path.join(self.base_mlff, "train_data.xyz") if self.base_mlff is not None else None)
                    if it > 1:
                        self.base_mlff = None
                    if self.meta["metad"] == True:
                        iteration.set_colvarengine(self.modules[2])
                    iteration.set_mdengine(self.modules[3], 
                                           replicas=self.meta["n_replicas"],
                                           mlff_model=os.path.join(self.base_mlff, "mlff_deployed.pth") if self.base_mlff is not None else None)
                    ## Dirty Manipulations
                    # iteration.status = "MD_FINISHED"
                if not iteration.run_ready():
                    raise ValueError(f"Active Learning {iter_name}: Error setting up iteration {it}.")
                if self.base_mlff is not None:
                    self.log_line(f"Active Learning {iter_name}: Base MLFF set to {self.base_mlff}")
                    iteration.status = "MLFF_COMPLETED"
                    iteration.force_fresh = False
                if not iteration.execute():
                    raise ValueError(f"Active Learning {iter_name}: Error running iteration {it}.")
                iteration.save_pickle()
                self.al_iterations.append(iteration)
                self.send_push_notification(f"Active Learning {self.run_name}: Iteration {it}/{self.max_iterations} completed.")
                if os.path.exists(os.path.join(self.run_dir, "STOP")):
                    self.log_line("STOP file found. Stopping iterations.") 
                    break
            except Exception as e:
                self.send_push_notification(f"Active Learning: Error in iteration {it}: {str(e)}")
                raise
            self.log_line(f"{iter_name}: Completed.") 


class ActiveLearningMLFFIteration:
    def __init__(self, inputs_dir, run_dir, iteration_name, verbose=False, force_fresh = True, meta={}):
        assert not None in [inputs_dir, run_dir, iteration_name]
        assert inputs_dir.startswith('/'), "inputs_dir must be an absolute path"
        assert run_dir.startswith('/'), "run_dir must be an absolute path"
        assert iteration_name, "iteration_name must be a non-empty string"
        
        if not os.path.exists(inputs_dir):
            raise ValueError(f"Active Learning {iteration_name}: Input directory {inputs_dir} does not exist.")
        if not os.path.exists(run_dir):
            raise ValueError(f"Active Learning {iteration_name}: Run directory {run_dir} does not exist.")

        self.run_dir = run_dir
        self.inputs_dir = inputs_dir
        self.iter_name = iteration_name
        self.run_name = os.path.basename(run_dir)
        self.meta = meta
        self.force_fresh = force_fresh
        
        self.iter_dir = os.path.join(self.run_dir, iteration_name)

        self.dft = []
        self.mlff = None
        self.metad_engine = None
        self.md = []
        self.verbose = verbose
        self.file_dir = os.path.dirname(__file__)
        self.status = "INITIALIZED"
        self.md_fail_check = meta["md_fail_check"]
        self.md_fail_frame_check = meta["md_fail_frame_check"]
        self.dft_fail_check = None
        
        self.execution_script = OrderedDict()
        self.execution_script["DFT_STARTED"] = self.step_dft_start
        self.execution_script["DFT_FINISHED"] = self.step_dft_finished
        self.execution_script["DFT_COMPLETED"] = self.step_dft_completed
        self.execution_script["DFT_DONE"] = self.step_dft_done
        self.execution_script["MLFF_STARTED"] = self.step_mlff_start
        self.execution_script["COLVAR_STARTED"] = self.step_colvar_start
        self.execution_script["MLFF_FINISHED"] = self.step_mlff_finished
        self.execution_script["MLFF_COMPLETED"] = self.step_mlff_completed
        self.execution_script["MD_START"] = self.step_md_start
        self.execution_script["MD_FINISHED"] = self.step_md_finished
        self.execution_script["MD_COMPLETED"] = self.step_md_completed
        self.execution_script["MD_DONE"] = self.step_md_done
        

        if os.path.exists(self.iter_dir):
            if self.force_fresh:
                raise ValueError(f"Active Learning {self.iter_name}: Iteration directory {self.iter_dir} already exists.")
            else:
                pk = os.path.join(self.iter_dir, "almodule.pkl")
                if not os.path.exists(pk):
                    raise ValueError(f"Active Learning {self.iter_name}: Iteration directory {self.iter_dir} exists but no pickled module found.")
                with open(pk, "rb") as f:
                    module = pickle.load(f)
                    if len(module.dft) > 0:
                        repl = len(module.dft)
                        self.set_dftengine("cp2k", replicas=repl)
                        for i in range(len(module.dft)):
                            self.dft[i].load_from_module(module.dft[i])
                    if module.mlff is not None:
                        self.set_mlengine("nequip")
                        self.mlff.load_from_module(module.mlff)
                    if hasattr(module, "metad_engine"):
                        if module.metad_engine is not None:
                            mod_type = list(ALLMODULES.keys())[list(ALLMODULES.values()).index(module.metad_engine.__class__)]
                            self.set_colvarengine(mod_type)
                            if mod_type in ["ce"]:
                                self.metad_engine.load_from_module(module.metad_engine)
                    elif module.metad_encoder is not None:
                        mod_type = list(ALLMODULES.keys())[list(ALLMODULES.values()).index(module.metad_engine.__class__)]
                        self.set_colvarengine(mod_type)
                        if mod_type in ["ce"]:
                            self.metad_engine.load_from_module(module.metad_encoder)
                    if len(module.md) > 0:
                        repl = len(module.md)
                        self.set_mdengine("lammps", replicas=repl)
                        for i in range(len(module.md)):
                            self.md[i].load_from_module(module.md[i])
                    self.status = module.status
    
    def log_line(self, line):
        entity_name = f"Active learning"
        print(f"{entity_name} {self.run_name} {self.iter_name}: {line}") if self.verbose else None

    @staticmethod
    def wait_for_runs(runs):
        for run in runs:
            while run.is_job_running():
                sleep(5)
    
    @staticmethod
    def get_failed_run_paths(runs, additional_pass=None):
        paths = []
        all_pass_criteria = ["COMPLETED"]
        if additional_pass is not None and isinstance(additional_pass, list) and len(additional_pass) > 0:
            all_pass_criteria += additional_pass
        for run in runs:
            if run.check_status() not in all_pass_criteria:
                paths.append(run.run_dir)
        return paths    
    
    @staticmethod
    def pickle_module(run_module):
        if isinstance(run_module, list):
            for module in run_module:
                pickle_file = os.path.join(module.run_dir, "module.pkl")
                shutil.rmtree(pickle_file, ignore_errors=True)
                with open(pickle_file, "wb") as f:
                    pickle.dump(module, f)
        else:
            pickle_file = os.path.join(run_module.run_dir, "module.pkl")
            shutil.rmtree(pickle_file, ignore_errors=True)
            with open(pickle_file, "wb") as f:
                pickle.dump(run_module, f)
    
    def check_all_completed(self, runs, additional_pass=None):
        all_pass_criteria = ["COMPLETED"]
        if additional_pass is not None and isinstance(additional_pass, list) and len(additional_pass) > 0:
            all_pass_criteria += additional_pass
        for run in runs:
            status = run.check_status()
            if status not in all_pass_criteria:
                if run in self.md:
                    if run.get_completed_nsteps() > 5:
                        continue
                return False
        return True
    
    def add_md_fail_criterion(self, iterval, filename, column_index, cancel_criteria):
        self.md_fail_check = {"iterval": iterval, "filename": filename, "column_index": column_index, "cancel_criteria": cancel_criteria}
    
    def md_criterion_check(self):
        if self.md_fail_check is None:
            return
        done = False
        while not done:
            done = True
            for run in self.md:
                run.check_from_file(filename=self.md_fail_check["filename"],
                                    column_index=self.md_fail_check["column_index"],
                                    criterion_type=self.md_fail_check["criterion_type"],
                                    threshold=self.md_fail_check["threshold"])
                # print(f"Cycle check: {run.run_name} - {run.status}")
                if run.is_job_running():
                    done = False
            sleep(self.md_fail_check["iterval"])

    def run_ready(self):
        ready = True and len(self.dft) > 0
        ready = ready and self.mlff is not None
        ready = ready and len(self.md) > 0
        if ready and self.status == "INITIALIZED":
            self.status = "READY"
        return ready
    
    def save_pickle(self):
        pk = os.path.join(self.iter_dir, "almodule.pkl")
        shutil.rmtree(pk, ignore_errors=True)
        with open(pk, "wb") as f:
            pickle.dump(self, f)
    
    def get_all_fail_frame_paths(self):
        paths = []
        for md_replica in self.md:
            paths.append(md_replica.get_fail_frame_path())
        return paths
    
    ###################################################
    # Here we initilize the drivers of each step
    ###################################################
    def set_dftengine(self, dft_name, replicas=1, previous_iter=None):
        self.dft = []
        if dft_name == "cp2k":
            from dftengines.cp2k import cp2k_driver
            
            perturb = 0.08
            dft_dir = os.path.abspath(os.path.join(self.iter_dir, "dft"))
            if previous_iter is None:
                self.log_line(f"No previous iteration. Setting up DFT of relaxed structure") 
                structure = os.path.abspath(os.path.join(self.inputs_dir, "relaxed_structure.pdb"))
            else:
                self.log_line(f"Setting up DFT of failed structures from previous iteration {previous_iter.run_name}") 
                structures = previous_iter.get_all_fail_frame_paths()
                assert len(structures) == replicas, f"Active Learning {self.iter_name}: Number of structures in previous iteration {len(structures)} does not match number of replicas {replicas}"
                perturb = None
            
            for walker in range(1, replicas + 1):
                input_file = os.path.abspath(os.path.join(self.inputs_dir, "cp2k.in"))
                walker_dir = os.path.join(dft_dir, "walker_" + str(walker))
                if previous_iter is not None:
                    structure = structures[walker-1]
                cp2k_sets = os.path.abspath(os.path.join(self.file_dir, "../cp2k_sets"))
                dft = cp2k_driver(input_file = input_file,
                                    run_name=self.iter_name + f"_walker{walker}",
                                    run_dir=walker_dir,
                                    verbose=self.verbose,
                                    meta=self.meta)
                dft.template_input_script({"${X_LATTICE_VECTOR}": f"{self.meta['cell'][0][0]} {self.meta['cell'][0][1]} {self.meta['cell'][0][2]}",
                                                "${Y_LATTICE_VECTOR}": f"{self.meta['cell'][1][0]} {self.meta['cell'][1][1]} {self.meta['cell'][1][2]}",
                                                "${Z_LATTICE_VECTOR}": f"{self.meta['cell'][2][0]} {self.meta['cell'][2][1]} {self.meta['cell'][2][2]}",
                                                "${EPS_SCF}": str(self.meta['cp2k_EPS_SCF'])})
                dft.add_coordinates_file(source=structure,
                                            dest="structure.xyz",
                                            perturb=perturb)
                dft.add_runtime_env("CP2K_DATA_DIR", cp2k_sets)
                self.dft.append(dft)
            
        else:
            raise ValueError(f"Active Learning {self.iter_name}: DFT engine {dft_name} not supported yet.")
        
    def set_mlengine(self, ml_name, previous_iter=None, base_train_data = None):
        self.mlff = None
        if ml_name == "nequip" or ml_name == "allegro":
            from mlmodels.nequip import nequip_driver # noqa
            
            if ml_name == "allegro":
                base_config = os.path.abspath(os.path.join(self.inputs_dir, "training_template_allegro.yaml"))
            else:
                base_config = os.path.abspath(os.path.join(self.inputs_dir, "training_template_nequip.yaml"))
            run_dir = os.path.abspath(os.path.join(self.iter_dir, "mlff"))
            self.mlff = nequip_driver(input_file = base_config,
                                    run_name=f"{self.run_name}-{self.iter_name}",
                                    run_dir=run_dir,
                                    verbose=self.verbose,
                                    meta=self.meta)
            # self.mlff.config_update({"max_epochs": 3})
            if base_train_data is not None:
                self.mlff.add_training_data(base_train_data)
            elif previous_iter is not None:
                train_data = previous_iter.mlff.get_train_dataset()
                self.mlff.add_training_data(train_data)
        
        else:
            raise ValueError(f"Active Learning {self.iter_name}: ML engine {ml_name} not supported yet.")
    
    def set_colvarengine(self, cv_name):
        self.metad_engine = None
        if cv_name == "ce":
            from mlmodels.mlcolvar import MLcolvar_driver # noqa
            
            base_config = os.path.abspath(os.path.join(self.inputs_dir, "mlcolvar.yaml"))
            run_dir = os.path.abspath(os.path.join(self.iter_dir, "mlcolvar"))
            self.metad_engine = MLcolvar_driver(input_file=base_config, 
                                run_name=f"{self.run_name}-{self.iter_name}", 
                                run_dir=run_dir, 
                                verbose=True)
        elif cv_name == "fixed":
            from colvarengines.fixedcolvar import FixedColvar_driver # noqa
            
            plumed_script_path = os.path.abspath(os.path.join(self.inputs_dir, "plumed_fixed.dat"))
            self.metad_engine = FixedColvar_driver(plumed_script_path = plumed_script_path)
            
        else:
            raise ValueError(f"Active Learning {self.iter_name}: COLVAR engine {cv_name} not supported yet.")
    
    def set_mdengine(self, md_name, replicas=1, mlff_model = None):
        self.md = []
        if md_name == "lammps":
            from mdengines.lammps import lammps_driver
            
            md_dir = os.path.abspath(os.path.join(self.iter_dir, "md"))
            for walker in range(1, replicas + 1):
                input_file = os.path.abspath(os.path.join(self.inputs_dir, "lammps.in"))
                walker_dir = os.path.join(md_dir, "walker_" + str(walker))
                initial_structure = os.path.abspath(os.path.join(self.inputs_dir, "relaxed_structure.pdb"))
                if mlff_model is None:
                    ml_model = self.mlff.get_serialized_model_file(complete_check=False)
                else:
                    ml_model = mlff_model
                plumed_file = os.path.abspath(os.path.join(self.inputs_dir, "plumed.dat"))
                md = lammps_driver(input_file = input_file, 
                                        run_name=self.iter_name + f"_walker{walker}",
                                        run_dir=walker_dir,
                                        verbose=self.verbose,
                                        meta=self.meta)
                md.add_coordinates_file(source=initial_structure, dest="data.lammps")
                md.add_coordinates_file(source=initial_structure, dest="reference_structure.pdb")
                md.template_input_script({"${MODEL_NEQUIP}": ml_model,
                                            "${SEED}": str(random.randint(1, 100))})
                md.add_aux_files(source=plumed_file, dest="plumed.dat")
                self.md.append(md)
        else:
            raise ValueError(f"Active Learning {self.iter_name}: MD engine {md_name} not supported yet.")
    
    
    ###################################################
    # Here we sequencially define each step of the iteration
    ###################################################
    def step_dft_start(self):
        for dft_replica in self.dft:
            dft_replica.run(dry_run = DRY_RUN)
            self.pickle_module(dft_replica)
        self.status = "DFT_STARTED"
    
    def step_dft_finished(self):
        self.log_line(f"Waiting for DFT calculations...") 
        self.wait_for_runs(self.dft)
        self.status = "DFT_FINISHED"
    
    def step_dft_completed(self):
        if not self.check_all_completed(self.dft):
            raise RuntimeError(f"Active Learning {self.iter_name}: DFT calculations did not complete successfully.")
        self.status = "DFT_COMPLETED"
    
    def step_dft_done(self):
        for dft_replica in self.dft:
            self.pickle_module(dft_replica)
            dft_replica.write_final_singlepoint(dest="final_structure.xyz", source_structure = "structure.xyz")
        self.status = "DFT_DONE"
    
    def step_mlff_start(self):
        for dft_replica in self.dft:
            self.mlff.add_training_data(frame_file=f"{dft_replica.run_dir}/final_structure.xyz")
        self.mlff.train()
        self.pickle_module(self.mlff)
        self.status = "MLFF_STARTED"
    
    def step_colvar_start(self):
        if self.metad_engine is None or not self.metad_engine.requires_training():
            return
        self.metad_engine.set_train_data(self.mlff.get_train_data_file())
        self.metad_engine.run(dry_run = DRY_RUN)
        self.pickle_module(self.metad_engine)
        self.status = "COLVAR_STARTED"
    
    def step_mlff_finished(self):
        self.log_line(f"Waiting for MLFF Training...") 
        self.wait_for_runs([self.mlff])
        if self.metad_engine is not None and self.metad_engine.requires_training():
            self.wait_for_runs([self.metad_engine])
        self.status = "MLFF_FINISHED"
    
    def step_mlff_completed(self):
        if not self.check_all_completed([self.mlff]):
            raise RuntimeError(f"Active Learning {self.iter_name}: MLFF training did not complete successfully.")
        if self.metad_engine is not None and self.metad_engine.requires_training() and not self.check_all_completed([self.metad_engine]):
            raise RuntimeError(f"Active Learning {self.iter_name}: COLVAR training did not complete successfully.")
        self.pickle_module(self.mlff)
        self.status = "MLFF_COMPLETED"
    
    def step_md_start(self):
        for md_replica in self.md:
            md_replica.set_enhanced_sampler(self.metad_engine) if self.metad_engine is not None else None
            md_replica.run(dry_run = DRY_RUN)
            self.pickle_module(md_replica)
        self.status = "MD_STARTED"
    
    def step_md_finished(self):
        self.log_line(f"Waiting for MD simulations...") 
        self.md_criterion_check()
        self.status = "MD_FINISHED"
    
    def step_md_completed(self):
        if not self.check_all_completed(self.md, additional_pass=["CANCELLED"]):
            paths = self.get_failed_run_paths(self.md, additional_pass=["CANCELLED"])
            raise RuntimeError(f"Active Learning {self.iter_name}: MD calculations did not complete successfully. Failed: {paths}")
        self.status = "MD_COMPLETED"
    
    def step_md_done(self):
        for md_replica in self.md:
            md_replica.create_fail_frame(self.md_fail_frame_check["method"], 
                                         save_pdb=True,
                                         **self.md_fail_frame_check["kwargs"])
            self.pickle_module(md_replica)
        self.status = "MD_DONE"

    ###################################################
    # Main execution function
    ###################################################
    def execute(self):
        
        skip_steps = 0
        if self.status not in ["INITIALIZED", "READY"]:
            if self.force_fresh:
                raise ValueError(f"Active Learning {self.iter_name}: Module status is not initialized.")
            if self.status == "COMPLETED":
                self.log_line(f"Module already completed in previous run.") 
                return True
            if self.status not in self.execution_script.keys():
                raise ValueError(f"Active Learning {self.iter_name}: Invalid status {self.status}")
            skip_steps = list(self.execution_script.keys()).index(self.status) + 1
        elif not self.run_ready():
            raise ValueError(f"Active Learning {self.iter_name}: Not all engines are set up.")
        
        for step, stepfunct in self.execution_script.items():
            if skip_steps > 0:
                skip_steps -= 1
                continue
            self.log_line(f"Executing {step}") 
            stepfunct()
            self.save_pickle()
            
        self.status = "COMPLETED"
        return True
    