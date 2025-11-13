import os
from abc import ABC, abstractmethod
from typing import Any, Dict, List, Union
import copy
import numpy as np  

from mlff_framework.modules.single_base import SingleBase
from mlff_framework.modules.utils.monitors import MonitorBase
from gslibs.utils.coordinates_io import any_to_ase

class ReplicatorBase(ABC):
    """Abstract base class for array element modifiers in the MLFF framework."""

    def __init__(self, args: Dict):
        required_args = self.get_required_args()
        for req_arg in required_args:
            if req_arg not in args:
                raise ValueError(f"[{type(self).__name__}]: "
                                 f"Missing required argument '{req_arg}' in args. "
                                 f"Provided args: {args}")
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
    def __init__(self, args: Dict):
        super().__init__(args)
        self.count_created = 0
        monitor: MonitorBase = args['monitor']
        traj_filename = args.get('trajectory_filename', 'system.xyz')
        self.structure_filename = args.get('structure_filename', 'structure.xyz')
        
        md_array_module = args['md_array_module']
        if len(md_array_module.module) == 0 or md_array_module.is_running():
            self.raise_error("MD array module must be completed before using MDfailCriterion replicator.")
        
        self.structures = []
        for mod in md_array_module.module:
            fail_idx = monitor.get_fail_idx(mod)
            tra_file = os.path.join(mod.driver_dir, traj_filename)
            if not os.path.exists(tra_file):
                self.raise_error(f"Trajectory file '{tra_file}' not found.")
            traj = any_to_ase(tra_file)
            if fail_idx >= 0:
                self.log_line(f"Replica '{mod.run_name}' failed at step {fail_idx}.")
                self.structures.append(traj[fail_idx])
            else:
                self.log_line(f"Replica '{mod.run_name}' did not fail "
                              f"(fail index {fail_idx}). Using last frame.")
                self.structures.append(traj[-1])
        
    def get_required_args(self) -> List[str]:
        return ['md_array_module', 'monitor']

    def modify(self, module: SingleBase) -> SingleBase:
        if self.count_created >= len(self):
            self.raise_error(f"Cannot create more than {len(self)} replicas.")
        new_module = copy.deepcopy(module)  # Here you would create a deep copy and modify it
        structure_filename = self.structure_filename
        try:
            structure = new_module.module.coordinate_files[structure_filename]
        except KeyError:
            self.raise_error(f"Structure file {structure_filename} not found in module.")
        structure = self.structures[self.count_created] # Replace with structure with one from analysis
        new_module.module.coordinate_files[structure_filename] = structure
        self.count_created += 1
        return new_module

    def __len__(self) -> int:
        return len(self.structures)

def replicator_resolver(replicator: Dict[str, Union[str, int, float]]) -> ReplicatorBase:
    """Resolves the replicator class from the given replicator dictionary.

    Args:
        replicator (Dict[str, Union[str, int, float]]): Dictionary containing the replicator type and its arguments.

    Returns:
        ReplicatorBase: An instance of the resolved monitor class.
    """

    replicator_type = replicator.pop('type', None)
    if replicator_type is None:
        raise ValueError("Replicator dictionary must contain a 'type' key.")
    
    
    if replicator_type.lower() == 'random_structure_perturbation':
        return StructurePertubator(replicator)
    elif replicator_type.lower() == 'identity':
        return Identity(replicator)
    elif replicator_type.lower() == 'md_fail_criterion':
        return MDfailCriterion(replicator)
    else:
        raise ValueError(f"Unknown replicator type '{replicator_type}'.")