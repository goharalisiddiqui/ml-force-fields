import os
from driverutils.slurm import slurm_driver
from io_coordinates import *
from io_misc import *
from time import sleep
from typing import Callable


class lammps_driver:
    def __init__(self, input_file, run_name, verbose=False, run_dir=None):
        if not os.path.exists(input_file):
            raise FileNotFoundError(f"LAMMPS: File {input_file} not found.")
        self.input_file = input_file
        with open(input_file, 'r') as f:
            input_script = f.readlines()
        self.input_script = input_script
        self.run_name = str(run_name)
        self.verbose = verbose
        print(f"LAMMPS {self.run_name}: Initialized LAMMPS driver code {run_name} with input file {input_file}") if verbose else None
        self.run_dir = run_dir
        self.data_files = {}
        self.aux_files = {}
        self.slurm_job = None
        self.status = "Initialized"
    
    def set_run_dir(self, run_dir):
        if not run_dir.startswith("/"):
            raise ValueError(f"LAMMPS {self.run_name}: Run directory must be an absolute path.")
        
        self.run_dir = run_dir
        print(f"LAMMPS {self.run_name}: Set run directory to {run_dir}")
    
    def add_data_file(self, source : str, dest: str, extra_info=None):
        if not os.path.exists(source):
            raise FileNotFoundError(f"LAMMPS {self.run_name}: File {source} not found.")
        dest = str(dest)
        
        if source.endswith(".lammps"):
            data = lammpsdata_to_ase(source)
        elif source.endswith(".pdb"):
            data = pdb_to_ase(source)
        elif source.endswith(".xyz"):
            data = xyz_to_ase(source)
        else:
            raise ValueError(f"LAMMPS {self.run_name}: Unsupported file type for {source}")
        if len(data) > 1:
            print(f"LAMMPS {self.run_name}: Warning: Multiple frames found in data file {source}. Using the first frame.")
        data = data[0]
        
        if dest.endswith(".lammps"):
            output = ase_to_lammpsdata(data, extra_info)
            self.data_files[dest] = output.split("\n")
        elif dest.endswith(".pdb"):
            output = ase_to_pdb(data)
        elif dest.endswith(".xyz"):
            output = ase_to_xyz(data)
        self.data_files[dest] = output.split("\n")
        
        print(f"LAMMPS {self.run_name}: Added data file {source} as {dest}") if self.verbose else None


    def add_aux_files(self, source, dest):
        if not os.path.exists(source):
            raise FileNotFoundError(f"LAMMPS {self.run_name}: File {source} not found.")
        dest = str(dest)
        
        with open(source, 'r') as f:
            data = f.readlines()
        self.aux_files[dest] = data
        print(f"LAMMPS {self.run_name}: Added auxiliary file {source} as {dest}") if self.verbose else None
        
    def template_aux_file(self, dest, template):
        if dest not in self.aux_files.keys():
            raise ValueError(f"LAMMPS {self.run_name}: Aux file {dest} not found.")
        found_keywords = [False for _ in range(len(template))]
        for index, old_line in enumerate(self.aux_files[dest]):
            new_line = old_line
            for ind, (key, value) in enumerate(template.items()):
                if key in old_line:
                    new_line = new_line.replace(key, value)
                    found_keywords[ind] = True
            self.aux_files[dest][index] = new_line
        not_found = [ind for ind, val in enumerate(found_keywords) if not val]
        if len(not_found) > 0:
            not_found = [list(template.keys())[ind] for ind in not_found]
            raise ValueError(f"LAMMPS {self.run_name}: Could not find keywords {','.join(not_found)} in destination file {dest}.")
        print(f"LAMMPS {self.run_name}: Template {dest} with {template}") if self.verbose else None
        
    def write_data_files(self):
        if self.status == "Initialized":
            self.create_run_dir()
        if not self.status == "Created":
            print(f"LAMMPS {self.run_name}: Running already. Skipping.")
            return
        
        for dest, data in self.data_files.items():
            with open(f"{self.run_dir}/{dest}", 'w') as f:
                f.writelines([line + "\n" for line in data])
            print(f"LAMMPS {self.run_name}: Wrote data file {dest} to {self.run_dir}") if self.verbose else None
    
    def write_aux_files(self):
        if self.status == "Initialized":
            self.create_run_dir()
        if not self.status == "Created":
            print(f"LAMMPS {self.run_name}: Running already. Skipping.")
            return
        
        for dest, data in self.aux_files.items():
            with open(f"{self.run_dir}/{dest}", 'w') as f:
                f.writelines([line + "\n" for line in data])
            print(f"LAMMPS {self.run_name}: Wrote file {dest} to {self.run_dir}") if self.verbose else None

    def create_run_dir(self):
        if self.run_dir is None:
            raise ValueError(f"LAMMPS {self.run_name}: Run directory not set.")
        if os.path.exists(self.run_dir):
            raise ValueError(f"LAMMPS {self.run_name}: Run directory {self.run_dir} already exists.")
        os.makedirs(self.run_dir)
        print(f"LAMMPS {self.run_name}: Created run directory {self.run_dir}") if self.verbose else None
        self.status = "Created"

    def template_input_script(self, template):
        found_keywords = [False for _ in range(len(template))]
        for index, old_line in enumerate(self.input_script):
            new_line = old_line
            for ind, (key, value) in enumerate(template.items()):
                if key in old_line:
                    new_line = new_line.replace(key, value)
                    found_keywords[ind] = True
            self.input_script[index] = new_line
        not_found = [ind for ind, val in enumerate(found_keywords) if not val]
        if len(not_found) > 0:
            not_found = [list(template.keys())[ind] for ind in not_found]
            raise ValueError(f"LAMMPS {self.run_name}: Could not find keywords {','.join(not_found)} in input script.")
        print(f"LAMMPS {self.run_name}: Template input script with {template}")

    def run(self):
        if self.status == "Initialized":
            self.create_run_dir()
        if not self.status == "Created":
            print(f"LAMMPS {self.run_name}: Running already. Skipping.")
            return
        self.write_data_files()
        self.write_aux_files()
        with open(f"{self.run_dir}/lammps.in", 'w') as f:
            f.writelines(self.input_script)
        print(f"LAMMPS {self.run_name}: Wrote input script to {self.run_dir}/lammps.in")
        self.slurm_job = slurm_driver(self.run_name, self.run_dir,
                                              partition="zencloud", time="3:00:00", mem="20G")
        self.slurm_job.add_preamble("conda deactivate || true")
        self.slurm_job.add_module("lammps/20240207-plumed")
        self.slurm_job.add_command("lmp -i lammps.in")
        self.slurm_job.write_slurm()
        
        # job_id = self.slurm_job.submit_slurm()
        # print(f"LAMMPS {self.run_name}: Submitted LAMMPS job with job ID {job_id}") if self.verbose else None
    
    def check_status(self):
        if self.slurm_job is None:
            return self.status
        self.status = self.slurm_job.check_status()
        return self.status
    
    def is_job_running(self):
        return self.check_status() in ["PENDING", "RUNNING", "COMPLETING"]
    
    def monitor_from_file(self, filename, column_index : int, cancel_criteria: Callable, interval=5):
        elapsed_time = 0
        if not self.is_job_running():
            raise ValueError(f"CP2K {self.run_name}: Slurm job not running. Status is {self.status}")
        filepath = os.path.join(self.run_dir, filename)
        if not os.path.exists(filepath):
            print(f"LAMMPS {self.run_name}: LAMMPS Waiting for file {filename} to appear...")
            while not os.path.exists(filepath) and self.is_job_running():
                sleep(interval)
                elapsed_time += interval
        elapsed_time = 0
        print(f"LAMMPS {self.run_name}: LAMMPS Monitoring file {filename}...")
        while self.is_job_running():
            with open(filepath, 'r') as f:
                line = f.readlines()
            if len(line) < 2:
                sleep(interval)
                elapsed_time += interval
                continue
            last_line = line[-1]
            if len(last_line.split()) < column_index:
                sleep(interval)
                elapsed_time += interval
                continue
            if cancel_criteria(float(last_line.split()[column_index])):
                self.slurm_job.cancel_job()
                print(f"LAMMPS {self.run_name}: LAMMPS job cancelled via monitoring file {filename}.") if self.verbose else None
                break
            
    def check_from_file(self, filename, column_index : int, cancel_criteria: Callable):
        if not self.is_job_running():
            return
        filepath = os.path.join(self.run_dir, filename)
        if not os.path.exists(filepath):
            return
        with open(filepath, 'r') as f:
            line = f.readlines()
        if len(line) < 2:
            return
        last_line = line[-1]
        if len(last_line.split()) < column_index:
            return
        if cancel_criteria(float(last_line.split()[column_index])):
            self.slurm_job.cancel_job()
            print(f"LAMMPS {self.run_name}: LAMMPS job cancelled via monitoring file {filename}.") if self.verbose else None
        
            
    def create_fail_frame(self, method, save_pdb=False, **kwargs):
        # if not self.status == "COMPLETED":
        #     return False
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
            
            
    def get_fail_frame_path(self):
        ffpath = f"{self.run_dir}/fail_frame.xyz"
        if not os.path.exists(ffpath):
            raise FileNotFoundError(f"LAMMPS {self.run_name}: Fail frame not found at {ffpath}")
        return ffpath
            
            
            
        