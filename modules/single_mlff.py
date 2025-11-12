import os 
from typing import List, Dict, Optional

from modules.single_base import SingleBase

class SingleMLFF(SingleBase):
    def __init__(self, 
                 module: str,
                 structures: List[str] = None,
                 mlff_config: Optional[Dict] = {},
                 data_filter: Optional[Dict] = {},
                 **base_kwargs
                 ):
        self.module_name = module
        self.module_type = "mlff"
        super().__init__(**base_kwargs)
        self.structures = structures if structures is not None else []
        self.mlff_config = mlff_config
        self.data_filter = data_filter
    
    def add_training_data(self, structure_file: str):
        self.structures.append(structure_file)
    
    def update_config_entries(self):
        if self.mlff_config:
            self.module.config_update(self.mlff_config)
    
    def filter_structures(self):
        if self.data_filter:
            self.log_line("Filtering training data based on provided criteria.")
            self.module.filter_training_data(self.data_filter)

    def prepare_module(self, force: bool = False):
        if hasattr(self, 'module') and self.module is not None and not force:
            self.raise_error(f"Module {self.run_name} already prepared.")
        self.module = None
        if self.module_name == "nequip":
            from gslibs.drivers.mlmodels.nequip import NequipDriver as MLFFDriver
        else:
            self.raise_error(f"MLFF module '{self.module_name}' not recognized.")
        input_file = os.path.abspath(os.path.join(self.system_input_dir, self.input_filename))
        run_dir = self.driver_dir
        mlff = MLFFDriver(input_file=input_file,
                            run_name=self.run_name,
                            run_dir=run_dir,
                            verbose=self.verbose,
                            meta=self.settings,
                            slurm_settings=self.slurm_settings,
                            )
        for structure in self.structures:
            if not os.path.exists(structure):
                self.raise_error(f"Structure file {structure} not found.")
            mlff.add_training_data(structure)
        self.module = mlff
        self.perform_module_setup()
        self.update_config_entries()
        self.filter_structures()
