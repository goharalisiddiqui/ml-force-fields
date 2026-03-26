import os 
from typing import List, Dict, Optional, Any

from modules.array_base import ArrayBase
from modules.single_md import SingleMD

class ArrayMD(ArrayBase):
    def __init__(self, 
                 module: str,
                 **base_kwargs,
                 ):
        self.module_name = module
        self.module_type = "md_array"
        super().__init__(**base_kwargs)
        self.input_root = base_kwargs["input_root"]

    def create_first_replica(self) -> SingleMD:
        single_md = SingleMD(
            system_name=self.system_name,
            run_name="replica_1",
            input_filename=self.input_filename,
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
        single_md.prepare_module()
        return single_md
    

    

        
   