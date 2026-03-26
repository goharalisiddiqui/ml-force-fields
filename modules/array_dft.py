import os 
from typing import List, Dict, Optional, Any

from modules.array_base import ArrayBase
from modules.single_dft import SingleDFT

class ArrayDFT(ArrayBase):
    def __init__(self, 
                 module: str,
                 structure_file: str,
                 **base_kwargs
                 ):
        self.module_name = module
        self.module_type = "dft_array"
        super().__init__(**base_kwargs)
        self.structure_file = structure_file
        self.input_root = base_kwargs["input_root"]

    def create_first_replica(self) -> SingleDFT:
        single_dft = SingleDFT(
            system_name=self.system_name,
            run_name="replica_1",
            input_filename=self.input_filename,
            structure_file=self.structure_file,
            input_root=self.input_root,
            run_root=self.run_dir,
            module=self.module_name,
            coordinate_files=self.coordinate_files,
            additional_files=self.additional_files,
            external_files=self.external_files,
            copy_directories=self.copy_directories,
            slurm_settings=self.slurm_settings,
            slurm_preamble=self.slurm_preamble,
            settings=self.settings,
            extra_precommands=self.extra_precommands,
            extra_postcommands=self.extra_postcommands,
            verbose=self.verbose,
            output_to_file=False,
            subdir_run=True,
        )
        return single_dft
    

    

        
   