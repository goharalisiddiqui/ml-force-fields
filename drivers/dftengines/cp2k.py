import argparse
import os
import numpy as np
from ase.io import read as ase_read
from ase.io.lammpsdata import write_lammps_data
from ase.io.proteindatabank import write_proteindatabank
from io import StringIO
from driverutils.slurm import slurm_driver
from io_coordinates import *
from pymatgen.io.cp2k.outputs import Cp2kOutput


class cp2k_driver:
    def __init__(self, input_file, run_name, verbose=False, run_dir=None):
        if not os.path.exists(input_file):
            raise FileNotFoundError(f"CP2K {self.run_name}: File {input_file} not found.")
        self.input_file = input_file
        with open(input_file, 'r') as f:
            input_script = f.readlines()
        self.input_script = input_script
        self.run_name = str(run_name)
        self.verbose = verbose
        print(f"CP2K {self.run_name}: Initialized CP2K driver code {run_name} with input file {input_file}") if verbose else None
        self.run_dir = run_dir
        self.data_files = {}
        self.aux_files = {}
        self.slurm_job = None
        self.runtime_env = {}
        self.status = "Initialized"
    
    def add_runtime_env(self, key, value):
        self.runtime_env[key] = value
        print(f"CP2K {self.run_name}: Added runtime environment variable {key} with value {value}") if self.verbose else None
    
    def set_run_dir(self, run_dir):
        if not run_dir.startswith("/"):
            raise ValueError(f"CP2K {self.run_name}: Run directory must be an absolute path.")
        
        self.run_dir = run_dir
        print(f"CP2K {self.run_name}: Set run directory to {run_dir}")
    
    def add_coordinates_file(self, source : str, dest: str, extra_info=None, perturb=None):
        dest = str(dest)
        data = self.read_coordinates_file(source)
        
        if len(data) > 1:
            print(f"CP2K {self.run_name}: Warning: Multiple frames found in coordinates file {source}. Using the first frame.")
        data = data[0]
        
        if perturb is not None:
            data.set_positions(data.get_positions() + np.random.uniform(-perturb, perturb, data.get_positions().shape))
        
        if dest.endswith(".lammps"):
            output = ase_to_lammpsdata(data, extra_info)
        elif dest.endswith(".pdb"):
            output = ase_to_pdb(data)
        elif dest.endswith(".xyz"):
            output = ase_to_xyz(data)
        self.data_files[dest] = output.split("\n")
        
        print(f"CP2K {self.run_name}: Added coordinates file {source} as {dest}") if self.verbose else None
        
    def read_coordinates_file(self, source : str, extra_info=None):
        if not os.path.exists(source):
            raise FileNotFoundError(f"CP2K {self.run_name}: File {source} not found.")
        if source.endswith(".lammps"):
            data = lammpsdata_to_ase(source)
        elif source.endswith(".pdb"):
            data = pdb_to_ase(source)
        elif source.endswith(".xyz"):
            data = xyz_to_ase(source)
        else:
            raise ValueError(f"CP2K {self.run_name}: Unsupported file type for {source}")
        return data

    def add_aux_files(self, source, dest):
        if not os.path.exists(source):
            raise FileNotFoundError(f"CP2K {self.run_name}: File {source} not found.")
        dest = str(dest)
        
        with open(source, 'r') as f:
            data = f.readlines()
        self.aux_files[dest] = data
        print(f"CP2K {self.run_name}: Added auxiliary file {source} as {dest}") if self.verbose else None
        
    def template_aux_file(self, dest, template):
        if dest not in self.aux_files.keys():
            raise ValueError(f"CP2K {self.run_name}: Aux file {dest} not found.")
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
            raise ValueError(f"CP2K {self.run_name}: Could not find keywords {','.join(not_found)} in destination file {dest}.")
        print(f"CP2K {self.run_name}: Template {dest} with {template}") if self.verbose else None
        
    def write_data_files(self):
        if self.status == "Initialized":
            self.create_run_dir()
        if not self.status == "Created":
            print(f"CP2K {self.run_name}: Running already. Skipping.")
            return
        
        for dest, data in self.data_files.items():
            with open(f"{self.run_dir}/{dest}", 'w') as f:
                f.writelines([line + "\n" for line in data])
            print(f"CP2K {self.run_name}: Wrote data file {dest} to {self.run_dir}") if self.verbose else None
    
    def write_aux_files(self):
        if self.status == "Initialized":
            self.create_run_dir()
        if not self.status == "Created":
            print(f"CP2K {self.run_name}: Running already. Skipping.")
            return
        
        for dest, data in self.aux_files.items():
            with open(f"{self.run_dir}/{dest}", 'w') as f:
                f.writelines([line + "\n" for line in data])
            print(f"CP2K {self.run_name}: Wrote file {dest} to {self.run_dir}") if self.verbose else None

    def create_run_dir(self):
        if self.run_dir is None:
            raise ValueError(f"CP2K {self.run_name}: Run directory not set.")
        if os.path.exists(self.run_dir):
            raise ValueError(f"CP2K {self.run_name}: Run directory {self.run_dir} already exists.")
        os.makedirs(self.run_dir)
        print(f"CP2K {self.run_name}: Created run directory {self.run_dir}") if self.verbose else None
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
            raise ValueError(f"CP2K {self.run_name}: Could not find keywords {','.join(not_found)} in input script.")
        print(f"CP2K {self.run_name}: Template input script with {template}") if self.verbose else None

    def run(self):
        if self.status == "Initialized":
            self.create_run_dir()
        if not self.status == "Created":
            print(f"CP2K {self.run_name}: Run already created. Skipping.")
            return
        self.write_data_files()
        self.write_aux_files()
        with open(f"{self.run_dir}/cp2k.in", 'w') as f:
            f.writelines(self.input_script)
        print(f"CP2K {self.run_name}: Wrote input script to {self.run_dir}/lammps.in") if self.verbose else None
        self.slurm_job = slurm_driver(self.run_name, self.run_dir,
                                              partition="zencloud", time="30:00:00", mem="60G")
        self.slurm_job.add_config("ntasks", 4)
        self.slurm_job.add_config("cpus-per-task", 8)
        
        self.slurm_job.add_module("load cp2k/9.1")
        
        self.slurm_job.add_env_var("OMP_NUM_THREADS", "8")
        for key, value in self.runtime_env.items():
            self.slurm_job.add_env_var(key, value)
        
        self.slurm_job.add_command("srun -n 4 cp2k.psmp -o cp2k.out -in cp2k.in")
        self.slurm_job.write_slurm()
        # self.slurm_job.submit_slurm()
    
    def check_status(self):
        if self.slurm_job is None:
            return self.status
        self.status = self.slurm_job.check_status()
        return self.status
    
    def is_job_running(self):
        return self.check_status() in ["PENDING", "RUNNING", "COMPLETING"]
    
    def write_final_singlepoint(self, dest, source_structure = "structure.xyz"):
        if '/' not in dest:
            dest = os.path.join(self.run_dir, dest)
        elif not dest.startswith("/"):
            raise ValueError(f"CP2K {self.run_name}: Destination file must be an absolute path or a filename to be stored in the iteration directory itself.")
        # self.check_status()
        # if self.status != "COMPLETED":
        #     print(f"CP2K {self.run_name}: Job not finished. Skipping.")
        #     return
        if not os.path.exists(f"{self.run_dir}/cp2k.out"):
            print(f"CP2K {self.run_name}: Output file not found. Skipping.")
            return
        output = Cp2kOutput(f"{self.run_dir}/cp2k.out")
        try:
            output.ran_successfully()
        except:
            print(f"CP2K {self.run_name}: Output file not found. Skipping.")
        output.parse_energies()
        output.parse_forces()
        # Extract the atoms and their positions
        if not source_structure.startswith("/"):
            source_structure = os.path.join(self.run_dir, source_structure)
        if not os.path.exists(source_structure):
            raise FileNotFoundError(f"CP2K {self.run_name}: File {source_structure} not found.")
        structure = self.read_coordinates_file(source_structure)[0]

        forces = np.squeeze(output.data["forces"])
        final_energy = output.final_energy

        # Unit conversion
        forces = forces * 51.422086190832  # Hartree/bohr to eV/Angstrom
        final_energy = final_energy * 27.211386245988  # Hartree to eV

        structure.info["total_energy"] = final_energy
        structure.set_array("forces", forces)

        # Write the XYZ file
        if dest.endswith(".lammps"):
            output = ase_to_lammpsdata(structure)
        elif dest.endswith(".pdb"):
            output = ase_to_pdb(structure)
        elif dest.endswith(".xyz"):
            output = ase_to_xyz(structure)
            
        output = output.split("\n")
        
        dest_dir = os.path.dirname(dest)
        if not os.path.exists(dest_dir):
            os.makedirs(dest_dir)
        with open(dest, 'w') as f:
            f.writelines([line + "\n" for line in output])
            print(f"CP2K {self.run_name}: Wrote final structure to {dest}") if self.verbose else None
        
        
        
        
        
            
            
        