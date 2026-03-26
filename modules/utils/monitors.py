import os
from abc import ABC, abstractmethod
from typing import Dict, List, Union
import math

from mlff_framework.modules.single_base import SingleBase

class MonitorBase(ABC):
    """Abstract base class for monitors which can be used to monitor a simulation run."""

    def __init__(self, args: Dict):
        required_args = self.get_required_args()
        for req_arg in required_args:
            if req_arg not in args:
                raise ValueError(f"[{type(self).__name__}]: Missing required argument '{req_arg}' in args.")
        self.args = args

    @abstractmethod
    def get_required_args(self) -> List[str]:
        """Return a list of required arguments for the monitor."""
        pass

    @abstractmethod
    def analyse(self, module: SingleBase) -> bool:
        """Modify a given array element.

        Args:
            module (SingleBase): The module instance to be analysed.

        Returns:
            bool: True if condition is met, False otherwise.
        """
        pass

    def log_line(self, message: str):
        print(f"[{type(self).__name__}]: {message}")
    
    def raise_error(self, message: str):
        raise ValueError(f"[{type(self).__name__}]: {message}")

# colvar_monitor
class COLVARMonitor(MonitorBase):
    """Monitors a column of COLVAR file during a simulation."""
    
    @property
    def valid_criteria(self) -> List[str]:
        return ['max', 'min', 'min_delta', 'max_delta']

    def get_required_args(self) -> List[str]:
        return ['threshold', 'criterion_type', 'column_name', 'plumed_filename']

    def get_values_from_colvar(self, 
                               plumed_file: str, 
                               col_idx: int, 
                               n_vals: int = 1,
                               reverse: bool = False
                            ) -> List[float]:
        if n_vals <= 0:
            self.raise_error("n_vals must be greater than zero.")
        values = []
        with open(plumed_file, 'r') as f:
            lines = f.readlines()
        for line in lines[::-1] if reverse else lines:
            if line.startswith('#') or line.strip() == '':
                continue
            parts = line.strip().split()
            if len(parts) <= col_idx:
                continue
            try:
                value = float(parts[col_idx])
                values.append(value)
            except ValueError:
                self.raise_error(f"Invalid value '{parts[col_idx]}' in PLUMED file '{plumed_file}'.")
            if len(values) >= n_vals:
                break
        return values
    
    def check_criterion(self) -> int:
        criterion_type = self.args['criterion_type'].lower()
        if criterion_type not in self.valid_criteria:
            self.raise_error(f"Invalid criterion_type '{criterion_type}'. "
                             f"Must be one of {self.valid_criteria}.")
        n_required_vals = 2 if 'delta' in criterion_type else 1
        return n_required_vals
    
    def criterion(self, vals) -> bool:
        criterion_type = self.args['criterion_type'].lower()
        threshold = self.args['threshold']
        if criterion_type == 'max':
            return vals[-1] >= threshold
        elif criterion_type == 'min':
            return vals[-1] <= threshold
        elif criterion_type == 'min_delta':
            delta = abs(vals[-1] - vals[-2])
            return delta <= threshold
        elif criterion_type == 'max_delta':
            delta = abs(vals[-1] - vals[-2])
            return delta >= threshold
    
    def check_plumed_file(self, plumed_file: str, col_idx: int) -> bool:
        n_required_vals = self.check_criterion()
        vals = self.get_values_from_colvar(plumed_file, 
                                           col_idx, 
                                           n_vals=n_required_vals,
                                           reverse=True)
        if len(vals) < n_required_vals:
            return False # Not enough data to evaluate criterion
        return self.criterion(vals)
    
    def get_plumed_file(self, module: SingleBase) -> Union[str, None]:
        driver_dir = module.driver_dir
        plumed_file = f"{driver_dir}/{self.args['plumed_filename']}"
        if not os.path.exists(plumed_file):
            # self.log_line(f"PLUMED file '{plumed_file}' not found "
            #               "in module driver directory. Assuming criterion not met.")
            return None, -1
        column_name = self.args['column_name']
        with open(plumed_file, 'r') as f:
            # Read the first line to find the column index
            header = f.readline().strip().split()
            header = [a for a in header if a not in ["#!", "FIELDS"]]  # Remove empty entries
            header = [h.upper() for h in header]
            if column_name.upper() not in header:
                self.log_line(f"Column '{column_name}' not found "
                                 f"in PLUMED file '{plumed_file}'.")
                return None, -1
            col_index = header.index(column_name.upper())
        return plumed_file, col_index
    
    def check_input_module(self, module: SingleBase):
        if module.module_type != 'md':
            self.raise_error(f"Can only be used with modules of type 'md' not {module.module_type}.")

    def analyse(self, module: SingleBase) -> bool:
        self.check_input_module(module)
        plumed_file, col_index = self.get_plumed_file(module)
        if plumed_file is None:
            return False
        criterion_reached = self.check_plumed_file(plumed_file, col_index)
        return criterion_reached
    
    def get_fail_idx(self, module: SingleBase) -> int:
        """Get the index of step when the criterion was met.

        Args:
            module (SingleBase): The module instance to be analysed.

        Returns:
            int: Index of the step when the criterion was met.
        """
        self.check_input_module(module)
        n_required_vals = self.check_criterion()
        plumed_file, col_idx = self.get_plumed_file(module)
        if plumed_file is None:
            self.log_line(f"PLUMED file ({plumed_file}) not found. Assuming no failure.")
            return -1
        values = self.get_values_from_colvar(plumed_file, 
                                             col_idx, 
                                             n_vals=math.inf,
                                             reverse=False,
                                            ) # Get all values
        
        for idx in range(n_required_vals - 1, len(values)):
            vals_to_check = values[idx - n_required_vals + 1: idx + 1]
            if self.criterion(vals_to_check):
                self.log_line(f"Criterion met at step {idx}.")
                if True: # Debugging info
                    self.log_line("Values: " + ", ".join(map(str, values)))
                    self.log_line("Threshold=" + str(self.args['threshold']))
                    self.log_line("Criterion type=" + self.args['criterion_type'])
                return idx
        self.log_line("Criterion not met in any step. Values: " + ", ".join(map(str, values)))
        return -1

def monitor_resolver(monitor: Dict[str, Union[str, int, float]]) -> MonitorBase:
    """Resolves the monitor class from the given monitor dictionary.

    Args:
        monitor (Dict[str, Union[str, int, float]]): Dictionary containing the monitor type and its arguments.

    Returns:
        MonitorBase: An instance of the resolved monitor class.
    """
    monitor_type = monitor.pop('type', None)
    if monitor_type is None:
        raise ValueError("Monitor dictionary must contain a 'type' key.")
    
    if monitor_type.lower() == 'colvar_monitor':
        return COLVARMonitor(monitor)
    else:
        raise ValueError(f"Unknown monitor type '{monitor_type}'.")