import os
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
        
        self.slurm_settings = {"partition": "zencloud", 
                               "time": "3:00:00", 
                               "mem": "20G"}
        
        self.slurm_preamble = ['conda deactivate || true']
        self.slurm_modules = ['lammps/20240207-plumed']
        self.slurm_commands = [f"lmp -i {self.input_filename}"]
        self.enhanced_sampler = None
            
    def create_fail_frame(self, method, save_pdb=False, **kwargs):
        if self.status not in ["COMPLETED", "CANCELLED"]:
            raise ValueError(f"LAMMPS {self.run_name}: Run status is not COMPLETED or CANCELLED. Cannot create fail frame.")
        if not os.path.exists(f"{self.run_dir}/lammps.traj"):
            raise FileNotFoundError(f"LAMMPS {self.run_name}: Completed LAMMPS trajectory file not found.")
        
        if method == "COLVAR":
            colvar_file = kwargs.get("colvar_file", "COLVAR")
            if not os.path.exists(f"{self.run_dir}/{colvar_file}"):
                raise FileNotFoundError(f"LAMMPS {self.run_name}: Tried to create fail frame by COLVAR method but colvar file {self.run_dir}/{colvar_file} not found.")

            kwargs = kwargs if kwargs is not None else {}
            metric = kwargs.get("metric", "CV")
            threshold = kwargs.get("threshold", 0.5)
            
            metric_values = plumed_outfile_reader(f"{self.run_dir}/{colvar_file}", columns=[metric])
            
            traj = lammpsdump_to_ase(f"{self.run_dir}/lammps.traj")
            
            
            # Atomic number correction # FIXME
            for frame in traj:
                elem_dict = {'1': 1, '2': 6, '3': 46, '4': 7}
                atns = frame.get_atomic_numbers()
                correct_atn = [elem_dict[str(elem)] for elem in atns]
                frame.set_atomic_numbers(correct_atn)
            
            if save_pdb:
                pdbtraj = ase_to_pdb(traj)
                with open(f"{self.run_dir}/traj.pdb", 'w') as f:
                    f.write(pdbtraj)
                print(f"LAMMPS {self.run_name}: Created pdb trajectory at {self.run_dir}/traj.pdb") if self.verbose else None
                
            
            
            if  len(metric_values) != len(traj):
                print(f"LAMMPS {self.run_name}: Number of frames in the trajectory file and the COLVAR file do not match. Will trim the trajectory file.")
                traj = traj[:len(metric_values)]
            
            fail_frame_timestamp = metric_values[metric_values[metric] > threshold]
            if len(fail_frame_timestamp) == 0:
                print(f"LAMMPS {self.run_name}: No frame failed the threshold {threshold}. Taking last frame.")
                fail_frame_timestamp = metric_values.index[-1]
            else:
                fail_frame_timestamp = fail_frame_timestamp.index[0]
            
            fail_frame_id = metric_values.index.get_loc(fail_frame_timestamp)
            fail_frame = traj[fail_frame_id]
            
            
            
            fail_xyz = ase_to_xyz(fail_frame)
            with open(f"{self.run_dir}/fail_frame.xyz", 'w') as f:
                f.write(fail_xyz)
            print(f"LAMMPS {self.run_name}: Created fail frame at {self.run_dir}/fail_frame.xyz") if self.verbose else None
        else:
            raise ValueError(f"LAMMPS {self.run_name}: Method {method} not recognized.")
    
    def set_enhanced_sampler(self, enhanced_sampler):
        self.enhanced_sampler = enhanced_sampler
    
    def run(self, dry_run=False):
        if self.enhanced_sampler is None:
            self.template_aux_file(dest="plumed.dat", template={"${LOAD_SECTION}": ''})
            self.template_aux_file(dest="plumed.dat", template={"${METAD_SECTION}": ''})
        else:
            self.template_aux_file(dest="plumed.dat", 
                                   template={"${LOAD_SECTION}": self.enhanced_sampler.get_load_section(self.run_dir)})
            self.template_aux_file(dest="plumed.dat", 
                                   template={"${METAD_SECTION}": self.enhanced_sampler.get_plumed_section()})
            self.add_binary_file(source=self.enhanced_sampler.get_encoder_path(), 
                               dest="encoder.pt")
        super().run(dry_run=dry_run)
        
        
    def get_fail_frame_path(self):
        ffpath = f"{self.run_dir}/fail_frame.xyz"
        if not os.path.exists(ffpath):
            raise FileNotFoundError(f"LAMMPS {self.run_name}: Fail frame not found at {ffpath}")
        return ffpath
            
            
            
        