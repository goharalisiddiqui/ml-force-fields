import os
from typing import List, Dict, Optional
from modules.single_base import SingleBase

class SingleDFT(SingleBase):
    def __init__(self,
                 system_name: str,
                 run_name: str, 
                 input_filename: str,
                 structure_file: str,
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
        self.module_type = "dft"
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
        if not os.path.exists(structure_file):
            self.raise_error(f"Structure file {structure_file} not found.")
        self.structure_file = structure_file

    def prepare_module(self, force: bool = False):
        if hasattr(self, 'module') and self.module is not None and not force:
            self.raise_error(f"Module {self.run_name} already prepared.")
        self.module = None
        input_file = os.path.abspath(os.path.join(self.system_input_dir, self.input_filename))
        self.collect_cell_info(self.structure_file)
        run_dir = os.path.join(self.run_dir, self.module_name)
        if self.module_name == "cp2k":
            from gslibs.drivers.dftengines.cp2k import Cp2kDriver
            cp2k_required_settings = ['cp2k_data_dir', 'cp2k_EPS_SCF']
            for setting in cp2k_required_settings:
                if setting not in self.settings:
                    self.raise_error(f"Missing required setting '{setting}' in settings.")    
            dft = Cp2kDriver(
                input_file=input_file,
                run_name=self.run_name,
                run_dir=run_dir,
                verbose=self.verbose,
                meta=self.settings,
            )
            dft.template_input_script({"${X_LATTICE_VECTOR}": f"{self.settings['cell'][0][0]} {self.settings['cell'][0][1]} {self.settings['cell'][0][2]}",
                                            "${Y_LATTICE_VECTOR}": f"{self.settings['cell'][1][0]} {self.settings['cell'][1][1]} {self.settings['cell'][1][2]}",
                                            "${Z_LATTICE_VECTOR}": f"{self.settings['cell'][2][0]} {self.settings['cell'][2][1]} {self.settings['cell'][2][2]}",
                                            "${EPS_SCF}": str(self.settings['cp2k_EPS_SCF'])})
            dft.add_coordinates_file(source=self.structure_file, dest="structure.xyz")
            dft.add_runtime_env("CP2K_DATA_DIR", self.settings['cp2k_data_dir'])
        else:
            raise ValueError(f"DFT Array {self.run_name}: DFT engine {self.module_name} not supported yet.")
        self.module = dft
        self.perform_module_setup()
        