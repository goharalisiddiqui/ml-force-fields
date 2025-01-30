import os 
from time import sleep
import shutil


class ActiveLearningIteration:
    def __init__(self, root_dir, run_name, iteration_name, verbose=False):
        assert not None in [root_dir, iteration_name]
        assert root_dir.startswith('/'), "root_dir must be an absolute path"
        assert iteration_name, "iteration_name must be a non-empty string"
        assert run_name, "run_name must be a non-empty string"
        
        self.root_dir = root_dir
        self.run_name = run_name
        self.iter_name = iteration_name
        
        self.run_dir = os.path.join(root_dir, run_name)
        self.iter_dir = os.path.join(self.run_dir, iteration_name)
        
        if os.path.exists(self.iter_dir):
            raise ValueError(f"Active Learning {self.iter_name}: Iteration directory {self.iter_dir} already exists.")

        if not os.path.exists(self.run_dir):
            os.makedirs(self.run_dir)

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
                input_file = os.path.abspath(os.path.join(self.file_dir, "../input/Pd_cage.inp"))
                walker_dir = os.path.join(dft_dir, "walker_" + str(walker))
                structure = os.path.abspath(os.path.join(self.file_dir, "../input/initial_structure.pdb")) if previous_iter is None else structures[walker-1]
                cp2k_sets = os.path.abspath(os.path.join(self.file_dir, "../cp2k_sets"))
                dft = cp2k_driver(input_file = input_file,
                                    run_name=self.iter_name + f"_walker{walker}",
                                    run_dir=walker_dir,
                                    verbose=self.verbose)
                dft.template_input_script({"${X_LATTICE_VECTOR}": "36.0 0.0 0.0",
                                                "${Y_LATTICE_VECTOR}": "0.0 36.0 0.0",
                                                "${Z_LATTICE_VECTOR}": "0.0 0.0 36.0",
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
            
            base_config = os.path.abspath(os.path.join(self.file_dir, "../input/training_template.yaml"))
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
                input_file = os.path.abspath(os.path.join(self.file_dir, "../input/input.lammps"))
                walker_dir = os.path.join(md_dir, "walker_" + str(walker))
                initial_structure = os.path.abspath(os.path.join(self.file_dir, "../input/initial_structure.pdb"))
                ml_model = self.mlff.get_serialized_model_file(complete_check=False)
                plumed_file = os.path.abspath(os.path.join(self.file_dir, "../input/plumed.dat"))
                md = lammps_driver(input_file = input_file, 
                                        run_name=self.iter_name + f"_walker{walker}",
                                        run_dir=walker_dir,
                                        verbose=self.verbose)
                md.add_data_file(source=initial_structure, 
                                    dest="data.lammps",
                                    extra_info={"atom_style": "atomic", 
                                                "units": "metal", 
                                                "specorder": ["H", "C", "Pd", "N"]})
                md.add_data_file(source=initial_structure, 
                                    dest="reference_structure.pdb",
                                    extra_info={"atom_style": "atomic", 
                                                "units": "metal", 
                                                "specorder": ["H", "C", "Pd", "N"]})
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
                print(f"Cycle check: {run.run_name} - {run.status}")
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
        
    
    def get_all_fail_frame_paths(self):
        paths = []
        for md_replica in self.md:
            paths.append(md_replica.get_fail_frame_path())
        return paths