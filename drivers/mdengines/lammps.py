import os
import numpy as np
from io_coordinates import *
from io_misc import *
from base import base_driver


class lammps_driver(base_driver):
    def __init__(self, input_file: str, 
                 run_name: str,
                 run_dir: str,
                 verbose=False,
                 meta: dict = {}):
        super().__init__(input_file, run_name, run_dir, verbose, meta)
        
        self.slurm_settings = {"partition": "gpucloud", 
                               "time": "3:00:00", 
                               "mem": "20G",
                               "ntasks": "1",
                               "cpus-per-task": "8",
                               "gres": "shard:4"}
        
        
        # self.slurm_settings = {"partition": "zencloud", 
        #                        "time": "3:00:00", 
        #                        "mem": "20G",
        #                        "ntasks": "1",
        #                        "cpus-per-task": "8"}
        
        self.slurm_preamble = []
        self.slurm_preamble.append('deactivate || true')
        self.slurm_preamble.append('conda deactivate || true')
        self.slurm_preamble.append('module purge')
        
        
        # self.slurm_preamble.append('export LD_LIBRARY_PATH=/mnt/projects/sne/Gohar/software_deck/stubs_cuda:$LD_LIBRARY_PATH')
        self.slurm_commands = []
        self.slurm_modules = []
        
        self.enhanced_sampler = None
        
    # FIXME: This function is a temporary fix. This should be done in a proper way
    def is_fail_frame_criterion_reached(self, method, save_pdb, **kwargs):
        if not os.path.exists(f"{self.run_dir}/lammps.traj"):
            return False
        
        if method == "COLVAR":
            colvar_file = kwargs.get("colvar_file", "COLVAR.fixed")
            if not os.path.exists(f"{self.run_dir}/{colvar_file}"):
                return False

            kwargs = kwargs if kwargs is not None else {}
            metric = kwargs.get("metric", "CV")
            criterion_type = kwargs.get("criterion_type", 'greater')
            threshold = kwargs.get("threshold", 0.5)
            
            metric_values = plumed_outfile_reader(f"{self.run_dir}/{colvar_file}", columns=[metric])
            
            traj = self.read_trajectory_file(f"{self.run_dir}/lammps.traj", use_meta=True)
            
            if save_pdb:
                pdbtraj = ase_to_pdb(traj)
                with open(f"{self.run_dir}/traj.pdb", 'w') as f:
                    f.write(pdbtraj)
                self.log_line(f"Created pdb trajectory at {self.run_dir}/traj.pdb")
            
            if len(metric_values) != len(traj):
                traj = traj[:len(metric_values)]
            
            if criterion_type == 'greater':
                reject_criterion = lambda x: x > threshold
            elif criterion_type == 'lesser':
                reject_criterion = lambda x: x < threshold
            else:
                raise ValueError(f"LAMMPS {self.run_name}: Criterion type {criterion_type} not recognized.")
            
            metric_values = metric_values[metric].to_numpy()
            fail_index = np.argmax(reject_criterion(metric_values))
            
            # print(f"\n\n {reject_criterion(metric_values[fail_index])} \n\n")
            
            return reject_criterion(metric_values[fail_index])
        
            
    def create_fail_frame(self, method, save_pdb=False, **kwargs):
        if self.status not in ["COMPLETED", "CANCELLED", "FAILED", "TIMEOUT"]:
            raise ValueError(f"LAMMPS {self.run_name}: Run status is {self.status} not COMPLETED, CANCELLED or FAILED. Cannot create fail frame.")
        if not os.path.exists(f"{self.run_dir}/lammps.traj"):
            raise FileNotFoundError(f"LAMMPS {self.run_name}: Completed LAMMPS trajectory file not found.")
        
        if method == "COLVAR":
            self.log_line("Using COLVAR method to create fail frame.")
            colvar_file = kwargs.get("colvar_file", "COLVAR.fixed")
            if not os.path.exists(f"{self.run_dir}/{colvar_file}"):
                raise FileNotFoundError(f"LAMMPS {self.run_name}: Tried to create fail frame by COLVAR method but colvar file {self.run_dir}/{colvar_file} not found.")

            kwargs = kwargs if kwargs is not None else {}
            metric = kwargs.get("metric", "CV")
            criterion_type = kwargs.get("criterion_type", 'greater')
            threshold = kwargs.get("threshold", 0.5)
            
            self.log_line(f"Checking file {colvar_file} using metric {metric} with criterion type {criterion_type} and threshold {threshold}.")
            
            metric_values = plumed_outfile_reader(f"{self.run_dir}/{colvar_file}", columns=[metric])
            
            traj = self.read_trajectory_file(f"{self.run_dir}/lammps.traj", use_meta=True)
            
            if save_pdb:
                pdbtraj = ase_to_pdb(traj)
                with open(f"{self.run_dir}/traj.pdb", 'w') as f:
                    f.write(pdbtraj)
                self.log_line(f"Created pdb trajectory at {self.run_dir}/traj.pdb")
            
            if len(metric_values) != len(traj):
                self.log_line(f"Number of frames in the trajectory file and the COLVAR file do not match. Will trim the trajectory file.")
                traj = traj[:len(metric_values)]
            
            if criterion_type == 'greater':
                reject_criterion = lambda x: x > threshold
            elif criterion_type == 'lesser':
                reject_criterion = lambda x: x < threshold
            else:
                raise ValueError(f"LAMMPS {self.run_name}: Criterion type {criterion_type} not recognized.")
            
            metric_values = metric_values[metric].to_numpy()
            fail_index = np.where(reject_criterion(metric_values) == True)[0]
            fail_index = fail_index[0] if len(fail_index) > 0 else -1 
            
            if fail_index == -1:
                self.log_line("No frame failed the accept criterion. Taking last frame.")
            else:
                self.log_line(f"Frame number {fail_index + 1} is the fail frame.")
                
            fail_frame = traj[fail_index]
            fail_xyz = ase_to_xyz(fail_frame)
            
            with open(f"{self.run_dir}/fail_frame.xyz", 'w') as f:
                f.write(fail_xyz)
            self.log_line(f"Created fail frame at {self.run_dir}/fail_frame.xyz")
        else:
            raise ValueError(f"LAMMPS {self.run_name}: Method {method} not recognized.")
    
    def set_enhanced_sampler(self, enhanced_sampler):
        self.enhanced_sampler = enhanced_sampler
    
    def run(self, dry_run=False):
        if self.enhanced_sampler is None:
            if "plumed.dat" in self.aux_files.keys():
                self.template_aux_file(dest="plumed.dat", template={"${LOAD_SECTION}": ''})
                self.template_aux_file(dest="plumed.dat", template={"${METAD_SECTION}": ''})
        else:
            plumed_custom_keywords = self.enhanced_sampler.get_plumed_custom_keywords(self.run_dir)
            templ = []
            for fi in plumed_custom_keywords:
                filename = os.path.basename(fi)
                self.add_aux_files(source=fi, dest=filename)
                templ.append(f"LOAD FILE={filename}")
            templ = "\n".join(templ)
            self.template_aux_file(dest="plumed.dat", 
                                   template={"${LOAD_SECTION}": templ})
            self.template_aux_file(dest="plumed.dat", 
                                   template={"${METAD_SECTION}": self.enhanced_sampler.get_plumed_section()})
            if self.enhanced_sampler.requires_training():
                self.add_binary_file(source=self.enhanced_sampler.get_encoder_path(), 
                                   dest="encoder.pt")
        
        extra_commands = self.slurm_commands
        extra_modules = self.slurm_modules
        self.slurm_modules = []
        self.slurm_commands = []
        self.slurm_modules.append('spack_x86_64_v3')
        if self.slurm_settings["partition"] in ["gpucloud", "wom"]:
            if self.slurm_settings["partition"] == "gpucloud":
                self.slurm_modules.append('/mnt/projects/sne/Gohar/software_deck/lammps-gpucloud/lib/modulefile')
            elif self.slurm_settings["partition"] == "wom":
                self.slurm_modules.append('/mnt/projects/sne/Gohar/software_deck/lammps-wom2/lib/modulefile')
            self.slurm_commands.append("source /mnt/projects/sne/Gohar/software_deck/pyenv-ffmd/bin/activate")
        else:
            self.slurm_modules.append('lammps/20240207-plumed')
        self.slurm_commands.append(f"cd {self.run_dir}")
        self.slurm_commands.append(f"srun -n $SLURM_NTASKS lmp -i {self.input_filename}")
        
        self.slurm_commands.extend(extra_commands)
        self.slurm_modules.extend(extra_modules)
        
        super().run(dry_run=dry_run)
        
        
    def get_fail_frame_path(self):
        ffpath = f"{self.run_dir}/fail_frame.xyz"
        if not os.path.exists(ffpath):
            raise FileNotFoundError(f"LAMMPS {self.run_name}: Fail frame not found at {ffpath}")
        return ffpath
    
    def get_completed_nsteps(self):
        if not os.path.exists(f"{self.run_dir}/lammps.traj"):
            return 0
        traj = self.read_trajectory_file(f"{self.run_dir}/lammps.traj", use_meta=True)
        return len(traj)
            
            
            
        