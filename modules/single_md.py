import os
from typing import List, Dict, Optional
from modules.single_base import SingleBase

class SingleMD(SingleBase):
    def __init__(self,
                 module: str,
                 **base_kwargs
                 ):
        self.module_name = module
        self.module_type = "md"
        super().__init__(**base_kwargs)

    def prepare_module(self, force: bool = False):
        if hasattr(self, 'module') and self.module is not None and not force:
            self.raise_error(f"Module {self.run_name} already prepared.")
        self.module = None
        input_file = os.path.abspath(os.path.join(self.system_input_dir, self.input_filename))
        run_dir = self.driver_dir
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
        