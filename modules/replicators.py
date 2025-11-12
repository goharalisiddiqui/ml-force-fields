from abc import ABC, abstractmethod
from typing import Any, Dict, List
import copy
import numpy as np  

from mlff_framework.modules.single_base import SingleBase

class ReplicatorBase(ABC):
    """Abstract base class for array element modifiers in the MLFF framework."""

    def __init__(self, args: Dict):
        required_args = self.get_required_args()
        for req_arg in required_args:
            if req_arg not in args:
                raise ValueError(f"[{type(self).__name__}]: Missing required argument '{req_arg}' in args.")
        self.args = args
        self.count_created = 0

    @abstractmethod
    def modify(self, module: SingleBase) -> SingleBase:
        """Modify a given array element.

        Args:
            module (SingleBase): The module instance to be modified.

        Returns:
            SingleBase: The modified module instance.
        """
        pass

    @abstractmethod
    def __len__(self) -> int:
        """Return the number of replicas produced."""
        raise NotImplementedError

    def log_line(self, message: str):
        print(f"[{type(self).__name__}]: {message}")
    
    def raise_error(self, message: str):
        raise ValueError(f"[{type(self).__name__}]: {message}")

class InputfileTemplater(ReplicatorBase):
    """Modifies the input file based on the provided template."""

    def modify(self, module: SingleBase) -> SingleBase:
        # Implement the modification logic using module
        raise NotImplementedError

class Identity(ReplicatorBase):
    """Returns the input module without any modification. Used for testing purposes."""

    def get_required_args(self) -> List[str]:
        return ['n_replicas']

    def modify(self, module: SingleBase) -> SingleBase:
        return copy.deepcopy(module)
    
    def __len__(self) -> int:
        return self.args['n_replicas']

class StructurePertubator(ReplicatorBase):
    """Modifies the structure file based on the provided parameters."""

    def get_required_args(self) -> List[str]:
        return ['perturbation_amplitude', 'n_replicas']

    def modify(self, module: SingleBase) -> SingleBase:
        if self.count_created >= len(self):
            self.raise_error(f"Cannot create more than {len(self)} replicas.")
        new_module = copy.deepcopy(module)  # Here you would create a deep copy and modify it
        structure_filename = self.args.get('structure_file_name', 'structure.xyz')
        try:
            structure = new_module.module.coordinate_files[structure_filename]
        except KeyError:
            self.raise_error(f"Structure file {structure_filename} not found in module.")
        perturb = self.args['perturbation_amplitude']
        if perturb is not None:
            structure.set_positions(structure.get_positions() + np.random.uniform(-perturb, perturb, structure.get_positions().shape))
        new_module.module.coordinate_files[structure_filename] = structure
        self.count_created += 1
        return new_module

    def __len__(self) -> int:
        return self.args['n_replicas'] 

class MDfailCriterion(ReplicatorBase):
    ''' 
    Analyses the MD trajectories from replicas of previous iteration 
    and selects structures based on a fail criterion or last frame if no fails.
    '''

    def get_required_args(self) -> List[str]:
        return ['perturbation_amplitude', 'n_replicas']

    def modify(self, module: SingleBase) -> SingleBase:
        if self.count_created >= len(self):
            self.raise_error(f"Cannot create more than {len(self)} replicas.")
        new_module = copy.deepcopy(module)  # Here you would create a deep copy and modify it
        structure_filename = self.args.get('structure_file_name', 'structure.xyz')
        try:
            structure = new_module.module.coordinate_files[structure_filename]
        except KeyError:
            self.raise_error(f"Structure file {structure_filename} not found in module.")
        perturb = self.args['perturbation_amplitude']
        if perturb is not None:
            structure.set_positions(structure.get_positions() + np.random.uniform(-perturb, perturb, structure.get_positions().shape))
        new_module.module.coordinate_files[structure_filename] = structure
        self.count_created += 1
        return new_module

    def __len__(self) -> int:
        return self.args['n_replicas'] 
