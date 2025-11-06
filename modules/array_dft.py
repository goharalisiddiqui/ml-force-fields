import pathlib
import sys
import os 
import shutil
import subprocess
import random
from time import sleep
import pickle
from typing import List, Dict, Optional, Any
from collections import OrderedDict
import warnings

from modules.array_base import ArrayBase
from modules.single_dft import SingleDFT

import numpy as np

class ArrayDFT(ArrayBase):
    def __init__(self, 
                 system_name: str,
                 run_name: str, 
                 input_filename: str,
                 structure_file: str,
                 input_root: str,
                 run_root: str,
                 module: str,
                 replicator: Dict[str, Any],
                 coordinate_files: Dict[str, str] = {},
                 additional_files: List[str] = [],
                 external_files: Dict[str, str] = {},
                 copy_directories: Dict[str, str] = {},
                 slurm_settings: Optional[Dict[str, str]] = {},
                 slurm_preamble: Optional[List[str]] = [],
                 settings: Optional[Dict] = {},
                 verbose: bool = True,
                 ):
        self.module_name = module
        self.module_type = "dft"
        super().__init__(
                         system_name=system_name,
                         run_name=run_name,
                         input_filename=input_filename,
                         input_root=input_root,
                         run_root=run_root,
                         replicator=replicator,
                         coordinate_files=coordinate_files,
                         additional_files=additional_files,
                         external_files=external_files,
                         copy_directories=copy_directories,
                         slurm_settings=slurm_settings,
                         slurm_preamble=slurm_preamble,
                         settings=settings,
                         verbose=verbose
                        )
        self.structure_file = structure_file
        self.input_root = input_root
        self.run_root = run_root

    def create_first_replica(self) -> SingleDFT:
        single_dft = SingleDFT(
            system_name=self.system_name,
            run_name="replica_1",
            input_filename=self.input_filename,
            structure_file=self.structure_file,
            input_root=self.input_root,
            run_root=os.path.join(self.run_root, self.run_name),
            module=self.module_name,
            coordinate_files=self.coordinate_files,
            additional_files=[],
            external_files={},
            copy_directories={},
            slurm_settings={},
            slurm_preamble=[],
            settings=self.settings,
            verbose=self.verbose,
            output_to_file=False,
        )
        return single_dft
    

    

        
   