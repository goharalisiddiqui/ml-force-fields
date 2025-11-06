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
import copy

import numpy as np
from abc import ABC, abstractmethod

from gslibs.utils.filesystem import backup_move
from gslibs.utils.coordinates_io import any_to_ase
from modules.single_base import SingleBase
from mlff_framework.modules.replicators import ReplicatorBase

class ArrayBase(SingleBase, ABC):
    def __init__(self, 
                 system_name: str,
                 run_name: str, 
                 input_filename: str,
                 input_root: str,
                 run_root: str,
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
        assert hasattr(self, 'module_name'), f"{type(self).__name__} must have a module_name attribute."
        if not hasattr(self, 'module_type'):
            self.module_type = "array"
        super().__init__(
                         system_name=system_name,
                         run_name=run_name,
                         input_filename=input_filename,
                         input_root=input_root,
                         run_root=run_root,
                         coordinate_files=coordinate_files,
                         additional_files=additional_files,
                         external_files=external_files,
                         copy_directories=copy_directories,
                         slurm_settings=slurm_settings,
                         slurm_preamble=slurm_preamble,
                         settings=settings,
                         verbose=verbose
                    )
        self.module_type = "array"
        if replicator['type'] == 'random_structure_perturbation':
            from mlff_framework.modules.replicators import StructurePertubator as replicator_cls
        elif replicator['type'] == 'identity':
            from mlff_framework.modules.replicators import Identity as replicator_cls
        else:
            self.raise_error(f"Unknown replicator type '{replicator['type']}'")
        self.replicator = replicator_cls(replicator)
        self.module = []

    @abstractmethod
    def create_first_replica(self) -> SingleBase:
        pass

    def prepare_module(self):
        self.module = []
        n_replicas = len(self.replicator)
        if n_replicas <= 0:
            self.raise_error("Number of replicas must be greater than zero.")
        initial_module = self.create_first_replica()
        self.module.append(initial_module)
        self.log_line(f"Prepared replica 1/{n_replicas}: {initial_module.run_name}")
        for i in range(1, n_replicas):
            new_module = copy.deepcopy(initial_module)
            new_module.run_name = f"replica_{i+1}"
            new_module.run_dir = os.path.join(self.run_dir, new_module.run_name)
            new_module.copy_module_output(new_module.run_dir)
            new_module.prepare_module(force=True)
            new_module = self.replicator.modify(new_module)
            self.module.append(new_module)
            self.log_line(f"Prepared replica {i+1}/{len(self.replicator)}: {new_module.run_name}")
    
    def execute(self, dry_run = False):
        self.prepare_module()
        for mod in self.module:
            mod.execute(dry_run=dry_run)
    

        
   