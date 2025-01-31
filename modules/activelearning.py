import os 
from time import sleep
import shutil
from fs import *
import pickle
from typing import List
import sys
import subprocess
from io_coordinates import *

class ActiveLearning:
    def __init__(self, system_name: str, 
                 run_name: str, 
                 max_iterations: int, 
                 input_root: str = os.path.dirname(os.path.dirname(__file__)) + "/input",
                 run_root: str = os.path.dirname(os.path.dirname(__file__)) + "/runs",
                 force_fresh = True,
                 modules: List[str] = ['cp2k', 'nequip', 'lammps'],
                 verbose: bool = False):
        assert not None in [system_name, run_name, max_iterations, input_root, verbose]
        assert input_root.startswith('/'), "input root must be an absolute path"
        assert run_root, "run root must be a non-empty string"
        system_input_dir = os.path.join(input_root, system_name)
        assert os.path.exists(system_input_dir), "Input for the system {system_name} not found."
        
        # Check if all necessary input files are present
        input_files = ["relaxed_structure.pdb", "cp2k.in", "training_template.yaml", "plumed.dat", "lammps.in"]
        check = [os.path.exists(os.path.join(system_input_dir, file)) for file in input_files]
        assert all(check), f"Active Learning: Missing input files {[a for a in input_files if check[input_files.index(a)] == False]}"
        
        if not os.path.exists(run_root):
            os.makedirs(run_root)
        run_dir = os.path.join(run_root, run_name)
        n_modules_to_load = 0
        if os.path.exists(run_dir):
            if force_fresh:
                backup_move(run_dir)
                print(f"Active Learning: Backed up existing run directory {run_dir}") if verbose else None
            else:
                print(f"Active Learning: Checking valid almodule pickled from previous run.") if verbose else None
                i = 1
                while os.path.exists(os.path.join(run_dir + f"iter{i}/almodule.pkl")):
                    i += 1
                print(f"Active Learning: Found {i - 1} valid iterations from previous run. Backing up the rest") if verbose else None
                n_modules_to_load = i - 1
                while os.path.exists(os.path.join(run_dir + f"iter{i}")):
                    backup_move(os.path.join(run_dir + f"iter{i}"))
                    i += 1
        else:
            os.makedirs(run_dir)
        
        self.system_name = system_name
        self.system_input_dir = system_input_dir
        self.run_name = run_name
        self.input_root = input_root
        self.run_root = run_root
        self.run_dir = run_dir
        self.modules = modules
        self.max_iterations = max_iterations
        self.verbose = verbose
        self.meta = {}
        
        self.al_iterations = []
        for i in range(1, n_modules_to_load + 1):
            iter_name = f"iter{i}"
            pickle_file = os.path.join(run_dir, iter_name, "almodule.pkl")
            with open(pickle_file, "rb") as f:
                iteration = pickle.load(f)
            self.al_iterations.append(iteration)
        print(f"Active Learning: Loaded {n_modules_to_load} iterations from previous run.") if verbose else None
        
        # Collect meta data about the structure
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
            x, y, z = xmax - xmin, ymax - ymin, zmax - zmin
            x, y, z = x + buffer, y + buffer, z + buffer
            x, y, z = int(x), int(y), int(z)
            cell = array([[x, 0, 0], [0, y, 0], [0, 0, z]]).astype(float)
        self.meta["cell"] = cell
        self.meta["specorder"] = ["H", "C", "Pd", "N"]

    def execute(self):
        # Create an ActiveLearning object
        completed_its = len(self.al_iterations)
        if completed_its >= self.max_iterations:
            print(f"Active Learning: All iterations completed.") if self.verbose else None
            return
        log_file = os.path.join(self.run_dir, f"alc.log")
        if os.path.exists(log_file):
            backup_move(log_file)
        
        tee = subprocess.Popen(["tee", log_file], stdin=subprocess.PIPE)
        # Cause tee's stdin to get a copy of our stdin/stdout (as well as that
        # of any child processes we spawn)
        os.dup2(tee.stdin.fileno(), sys.stdout.fileno())
        os.dup2(tee.stdin.fileno(), sys.stderr.fileno())
        
        for it in range(completed_its + 1, self.max_iterations):
            iter_name = f"iter{it}"
            iteration = ActiveLearningMLFFIteration(self.system_input_dir, self.run_dir, iter_name, verbose=self.verbose, meta=self.meta)
            iteration.set_dftengine(self.modules[0], replicas=3)
            iteration.set_mlengine(self.modules[1])
            iteration.set_mdengine(self.modules[2], replicas=3)
            if not iteration.run_ready():
                raise ValueError(f"Active Learning {iter_name}: Error setting up iteration {it}.")
            if not iteration.execute():
                raise ValueError(f"Active Learning {iter_name}: Error running iteration {it}.")
            iteration.save_pickle()
            print(f"Active Learning {iter_name}: Completed iteration {it+1}/{self.max_iterations}")


class ActiveLearningMLFFIteration:
    def __init__(self, inputs_dir, run_dir, iteration_name, verbose=False, meta={}):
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
        
        self.iter_dir = os.path.join(self.run_dir, iteration_name)
        if os.path.exists(self.iter_dir):
            raise ValueError(f"Active Learning {self.iter_name}: Iteration directory {self.iter_dir} already exists.")

        self.dft = []
        self.mlff = None
        self.md = []
        self.verbose = verbose
        self.file_dir = os.path.dirname(__file__)
        self.status = "INITIALIZED"

    def run_ready(self):
        ready = True and len(self.dft) > 0
        ready = ready and self.mlff is not None
        ready = ready and len(self.md) > 0
        if ready:
            self.status = "READY"
        return ready

    def set_dftengine(self, dft_name, replicas=1, previous_iter=None):
        if dft_name == "cp2k":
            from dftengines.cp2k import cp2k_driver
            
            perturb = 0.08
            dft_dir = os.path.abspath(os.path.join(self.iter_dir, "dft"))
            if previous_iter is not None:
                structures = previous_iter.get_all_fail_frame_paths()
                assert len(structures) == replicas, f"Active Learning {self.iter_name}: Number of structures in previous iteration {len(structures)} does not match number of replicas {n_replicas}"
                perturb = None
            for walker in range(1, replicas + 1):
                input_file = os.path.abspath(os.path.join(self.inputs_dir, "cp2k.in"))
                walker_dir = os.path.join(dft_dir, "walker_" + str(walker))
                structure = os.path.abspath(os.path.join(self.inputs_dir, "relaxed_structure.pdb")) if previous_iter is None else structures[walker-1]
                cp2k_sets = os.path.abspath(os.path.join(self.file_dir, "../cp2k_sets"))
                dft = cp2k_driver(input_file = input_file,
                                    run_name=self.iter_name + f"_walker{walker}",
                                    run_dir=walker_dir,
                                    verbose=self.verbose,
                                    meta=self.meta)
                dft.template_input_script({"${X_LATTICE_VECTOR}": f"{self.meta['cell'][0][0]} {self.meta['cell'][0][1]} {self.meta['cell'][0][2]}",
                                                "${Y_LATTICE_VECTOR}": f"{self.meta['cell'][1][0]} {self.meta['cell'][1][1]} {self.meta['cell'][1][2]}",
                                                "${Z_LATTICE_VECTOR}": f"{self.meta['cell'][2][0]} {self.meta['cell'][2][1]} {self.meta['cell'][2][2]}",
                                                "${EPS_SCF}": "1e-06"})
                dft.add_coordinates_file(source=structure,
                                            dest="structure.xyz",
                                            perturb=perturb)
                dft.add_runtime_env("CP2K_DATA_DIR", cp2k_sets)
                self.dft.append(dft)
            
        else:
            raise ValueError(f"Active Learning {self.iter_name}: DFT engine {dft_name} not supported yet.")
        
    def set_mlengine(self, ml_name):
        if ml_name == "nequip":
            from mlmodels.nequip import nequip_driver # noqa
            
            base_config = os.path.abspath(os.path.join(self.inputs_dir, "training_template.yaml"))
            run_dir = os.path.abspath(os.path.join(self.iter_dir, "mlff"))
            self.mlff = nequip_driver(base_config = base_config,
                                    run_dir=run_dir,
                                    run_name=f"{self.run_name}-{self.iter_name}",
                                    verbose=self.verbose)
            self.mlff.config_update({"max_epochs": 3})
        
        else:
            raise ValueError(f"Active Learning {self.iter_name}: ML engine {ml_name} not supported yet.")
    
    def set_mdengine(self, md_name, replicas=1, metad=False):
        if md_name == "lammps":
            from mdengines.lammps import lammps_driver
            
            md_dir = os.path.abspath(os.path.join(self.iter_dir, "md"))
            for walker in range(1, replicas + 1):
                input_file = os.path.abspath(os.path.join(self.inputs_dir, "lammps.in"))
                walker_dir = os.path.join(md_dir, "walker_" + str(walker))
                initial_structure = os.path.abspath(os.path.join(self.inputs_dir, "relaxed_structure.pdb"))
                ml_model = self.mlff.get_serialized_model_file(complete_check=False)
                plumed_file = os.path.abspath(os.path.join(self.inputs_dir, "plumed.dat"))
                md = lammps_driver(input_file = input_file, 
                                        run_name=self.iter_name + f"_walker{walker}",
                                        run_dir=walker_dir,
                                        verbose=self.verbose,
                                        meta=self.meta)
                md.add_coordinates_file(source=initial_structure, dest="data.lammps")
                md.add_coordinates_file(source=initial_structure, dest="reference_structure.pdb")
                md.template_input_script({"${MODEL_NEQUIP}": ml_model,
                                            "${SEED}": "42"})
                md.add_aux_files(source=plumed_file, dest="plumed.dat")
                if metad:
                    md.template_aux_file(dest="plumed.dat", template={"${METAD_LINE}": 'METAD ARG=CV SIGMA=100 HEIGHT=5 PACE=100 LABEL=metad FILE=HILLS',
                                                                    "${PRINT_LINE}": 'PRINT ARG=CV,metad.bias STRIDE=10 FILE=COLVAR'})
                else:
                    md.template_aux_file(dest="plumed.dat", template={"${METAD_LINE}": '',
                                                                   "${PRINT_LINE}": 'PRINT ARG=CV STRIDE=10 FILE=COLVAR'})
                self.md.append(md)
        else:
            raise ValueError(f"Active Learning {self.iter_name}: MD engine {md_name} not supported yet.")
    
    @staticmethod
    def wait_for_runs(runs):
        for run in runs:
            while run.is_job_running():
                sleep(5)
    
    @staticmethod 
    def check_all_completed(runs, additional_pass=None):
        for run in runs:
            if run.check_status() != "COMPLETED":
                if additional_pass is not None and run.checkstatus() in additional_pass:
                    continue
                return False
        return True
    
    @staticmethod
    def cycle_criteria_check(runs, interval=5, **criteria):
        done = False
        while not done:
            done = True
            for run in runs:
                run.check_from_file(**criteria)
                print(f"Cycle check: {run.iter_name} - {run.status}")
                sleep(interval)
                if run.is_job_running():
                    done = False
                
        
    
    def execute(self):
        if not self.run_ready():
            raise ValueError(f"Active Learning {self.iter_name}: Not all engines are set up.")
        
        for dft_replica in self.dft:
            dft_replica.run()
        self.status = "DFT"
        print(f"Active Learning {self.iter_name}: Waiting for DFT calculations...") if self.verbose else None
        # self.wait_for_runs(self.dft)
        # if not self.check_all_completed(self.dft):
        #     raise RuntimeError(f"Active Learning {self.iter_name}: DFT calculations did not complete successfully.")
        
        for dft_replica in self.dft:
            # for debug purposes
            shutil.copyfile("debug_sample/dft/6/output.out", f"{dft_replica.run_dir}/cp2k.out")
            ##
            dft_replica.write_final_singlepoint(dest="final_structure.xyz", source_structure = "structure.xyz")
            self.mlff.add_training_frame(frame_file=f"{dft_replica.run_dir}/final_structure.xyz")
        
        self.mlff.train()
        self.status = "MLFF"
        print(f"Active Learning {self.iter_name}: Waiting for MLFF Training...") if self.verbose else None
        # for debug purposes
        shutil.copyfile("debug_sample/mlff/mlff_Pd-cage_deployed.pth", f"{self.mlff.run_dir}/mlff_deployed.pth")
        ##
        # self.wait_for_runs([self.mlff])
        # self.check_all_completed([self.mlff])

        for md_replica in self.md:
            md_replica.run()
            # for debug purposes
            shutil.copyfile("debug_sample/md/6/lammps.traj", f"{md_replica.run_dir}/lammps.traj")
            shutil.copyfile("debug_sample/md/6/COLVAR", f"{md_replica.run_dir}/COLVAR")
            ##
        self.status = "MD"
        print(f"Active Learning {self.iter_name}: Waiting for MD simulations...") if self.verbose else None
        # self.cycle_criteria_check(self.md, 
        #                           interval=5, 
        #                           filename="COLVAR", 
        #                           column_index=1, 
        #                           cancel_criteria=lambda x: x > 0.0)
        # self.check_all_completed(self.md, additional_pass=["CANCELLED"])
        
        for md_replica in self.md:
            md_replica.create_fail_frame('COLVAR', save_pdb=True)

        self.status = "COMPLETED"
        return True
    
    def save_pickle(self):
        with open(os.path.join(self.iter_dir, "almodule.pkl"), "wb") as f:
            pickle.dump(self, f)
        
    
    def get_all_fail_frame_paths(self):
        paths = []
        for md_replica in self.md:
            paths.append(md_replica.get_fail_frame_path())
        return paths