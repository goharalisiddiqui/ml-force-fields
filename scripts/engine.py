import os
import sys
# Add the path to the engine module to the system path
sys.path.append(os.path.join(os.path.dirname(
    os.path.dirname(__file__)), 'drivers'))
sys.path.append(os.path.join(os.path.dirname(
    os.path.dirname(__file__)), 'utils'))

from mdengines.lammps import lammps_driver
from dftengines.cp2k import cp2k_driver

# lmp = lammps_driver(input_file = "../input/input.lammps", 
#                     run_name="test",
#                     run_dir=os.path.abspath("../runs/test"),
#                     verbose=True)
# lmp.add_data_file(source="../input/initial_structure.pdb", 
#                   dest="data.lammps",
#                   extra_info={"atom_style": "atomic", 
#                               "units": "metal", 
#                               "specorder": ["H", "C", "Pd", "N"]})
# lmp.add_data_file(source="../input/initial_structure.pdb", 
#                   dest="reference_structure.pdb",
#                   extra_info={"atom_style": "atomic", 
#                               "units": "metal", 
#                               "specorder": ["H", "C", "Pd", "N"]})

# lmp.template_input_script({"${MODEL_NEQUIP}": os.path.abspath("../../mlff_framework/runs/run5/14/mlff/mlff_Pd-cage_deployed.pth"),
#                            "${SEED}": "42"})
# lmp.add_aux_files(source="../input/plumed.dat", dest="plumed.dat")
# lmp.template_aux_file(dest="plumed.dat", template={"${METAD_LINE}": '',
#                                                    "${PRINT_LINE}": 'PRINT ARG=CV STRIDE=10 FILE=COLVAR'})
# lmp.run()
# lmp.monitor_from_file("COLVAR", 1, lambda x: x > 0.0)  


dft = cp2k_driver(input_file = "../input/Pd_cage.inp",
                    run_name="test",
                    run_dir=os.path.abspath("../runs/test"),
                    verbose=True)
dft.template_input_script({"${X_LATTICE_VECTOR}": "36.0 0.0 0.0",
                            "${Y_LATTICE_VECTOR}": "0.0 36.0 0.0",
                            "${Z_LATTICE_VECTOR}": "0.0 0.0 36.0",
                            "${EPS_SCF}": "1e-06"})
dft.add_coordinates_file(source="../input/initial_structure.pdb", 
                         dest="structure.xyz",
                         perturb=0.08)

dft.add_runtime_env("CP2K_DATA_DIR", os.path.abspath("../cp2k_sets"))

# dft.run()
dft.write_final_singlepoint(os.path.abspath("../runs/test/teststructextract.xyz"), source_structure = "structure.xyz")

