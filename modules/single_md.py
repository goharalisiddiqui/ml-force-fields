import os
from typing import List, Dict, Optional
from modules.single_base import SingleBase

class SingleMD(SingleBase):
    def __init__(self,
                 system_name: str,
                 run_name: str, 
                 input_filename: str,
                 input_root: str,
                 run_root: str,
                 module: str,
                 coordinate_files: Dict[str, str] = {},
                 additional_files: List[str] = [],
                 external_files: Dict[str, str] = {},
                 copy_directories: Dict[str, str] = {},
                 slurm_settings: Optional[Dict[str, str]] = {},
                 slurm_preamble: Optional[List[str]] = [],
                 settings: Optional[Dict] = {},
                 verbose: bool = False,
                 output_to_file: bool = True,
                ):
        self.module_name = module
        self.module_type = "md"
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
                         verbose=verbose,
                         output_to_file=output_to_file,
                        )

    def prepare_module(self, force: bool = False):
        if hasattr(self, 'module') and self.module is not None and not force:
            self.raise_error(f"Module {self.run_name} already prepared.")
        self.module = None
        input_file = os.path.abspath(os.path.join(self.system_input_dir, self.input_filename))
        run_dir = os.path.join(self.run_dir, self.module_name)
        if self.module_name == "lammps":
            from gslibs.drivers.mdengines.lammps import LAMMPSDriver
            lammps_required_settings = []
            for setting in lammps_required_settings:
                if setting not in self.settings:
                    self.raise_error(f"Missing required setting '{setting}' in settings.")    
            md = LAMMPSDriver(
                input_file=input_file,
                run_name=self.run_name,
                run_dir=run_dir,
                verbose=self.verbose,
                meta=self.settings,
            )
        else:
            raise ValueError(f"DFT Array {self.run_name}: DFT engine {self.module_name} not supported yet.")
        self.module = md
        self.perform_module_setup()
        