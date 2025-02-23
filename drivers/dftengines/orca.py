import argparse
import os
import numpy as np
from io_coordinates import *
from pymatgen.io.cp2k.outputs import Cp2kOutput
from base import base_driver


class orca_driver(base_driver):
    def __init__(self, input_file, 
                 run_name: str, 
                 run_dir: str,
                 verbose=False,
                 meta: dict = {}): 
        super().__init__(input_file, run_name, run_dir, verbose, meta)
        
        self.slurm_settings = {"partition": "zencloud", 
                               "time": "30:00:00", 
                               "mem": "60G",
                               "ntasks": 4,
                               "cpus-per-task": 8}
        self.runtime_env = {"OMP_NUM_THREADS": "8"}
        self.slurm_modules = ['orca/6.0.0']
        self.slurm_commands = []
        self.slurm_commands.append(f"mkdir rundir")
        self.slurm_commands.append(f"cd rundir")
        self.slurm_commands.append(f"cp ../* .")
        self.slurm_commands.append(f"$ORCA_HOME/orca {self.input_filename} >> ../orca.out")
    
    def write_final_singlepoint(self, dest, source_structure = "structure.xyz"):
        if '/' not in dest:
            dest = os.path.join(self.run_dir, dest)
        elif not dest.startswith("/"):
            raise ValueError(self.get_log_lines("Destination file must be an absolute path or a filename to be stored in the iteration directory itself."))
        self.check_status()
        if self.status != "COMPLETED":
            self.log_line("Job not finished. Skipping.")
            return
        if not os.path.exists(f"{self.run_dir}/cp2k.out"):
            self.log_line("Output file not found. Skipping.")
            return
        

        
        # output = Cp2kOutput(f"{self.run_dir}/cp2k.out")
        # try:
        #     output.ran_successfully()
        # except:
        #     self.log_line("Output file not found. Skipping.")
        # output.parse_energies()
        # output.parse_forces()
        
        forces = np.squeeze(output.data["forces"])
        final_energy = output.final_energy
        
        # Unit conversion
        forces = forces * 51.422086190832  # Hartree/bohr to eV/Angstrom
        final_energy = final_energy * 27.211386245988  # Hartree to eV
        
        
        
        # Extract the atoms and their positions
        if not source_structure.startswith("/"):
            source_structure = os.path.join(self.run_dir, source_structure)
        if not os.path.exists(source_structure):
            raise FileNotFoundError(self.get_log_lines("File {source_structure} not found."))
        structure = self.read_trajectory_file(source_structure)[0]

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
            lines = [line + "\n" for line in output if len(line) > 0]
            f.writelines(lines)
            self.log_line("Wrote final structure to {dest}")
        
        
        
        
        
            
            
        