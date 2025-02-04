import os
import sys
import numpy as np
import shutil
# Add the path to the my modules so all scripts can import them
sys.path.append(os.path.join(os.path.dirname(__file__), 'drivers'))
sys.path.append(os.path.join(os.path.dirname(__file__), 'utils'))
sys.path.append(os.path.join(os.path.dirname(__file__), 'modules'))


from mlmodels.mlcolvar import MLcolvar_driver
from mdengines.lammps import lammps_driver
from utils.io_coordinates import pdb_to_ase

in_file = os.path.abspath("input/Pd-cage-endoN/mlcolvar.yaml")
run_dir = os.path.abspath("runs/test_ml")
ml = MLcolvar_driver(input_file=in_file, 
                     run_name="test", 
                     run_dir=run_dir, 
                     verbose=True)
train_data = os.path.abspath("runs/run1/iter1/mlff/train_data.xyz")
ml.set_train_data(train_data)
ml.run(dry_run=True)
shutil.copy2("runs/test/encoder.pt", "runs/test_ml/encoder.pt")


inputs_dir = os.path.abspath("input/Pd-cage-endoN")
md_dir = os.path.abspath("runs/test2/md")
walker = 1
input_file = os.path.abspath(os.path.join(inputs_dir, "lammps.in"))
walker_dir = os.path.join(md_dir, "walker_" + str(walker))
initial_structure = os.path.abspath(os.path.join(inputs_dir, "relaxed_structure.pdb"))
ml_model = os.path.abspath("runs/run1/iter1/mlff/mlff_deployed.pth")
plumed_file = os.path.abspath(os.path.join(inputs_dir, "plumed.dat"))


meta = {"specorder": ["H", "C", "Pd", "N"]}
structure = pdb_to_ase(initial_structure)
if len(structure) != 1:
    raise ValueError(f"Test: More than one structure found in relaxed_structure.pdb")
structure = structure[0]
coordinates = structure.get_positions()
cell = structure.get_cell()
if (cell == 0).all():
    buffer = 5.0
    xmin, ymin, zmin = coordinates.min(axis=0) 
    xmax, ymax, zmax = coordinates.max(axis=0)
    x, y, z = xmax, ymax, zmax # FIXME: Find a better way to do this
    x, y, z = x + buffer, y + buffer, z + buffer
    x, y, z = int(x), int(y), int(z)
    cell = np.array([[x, 0, 0], [0, y, 0], [0, 0, z]]).astype(float)
meta["cell"] = cell

md = lammps_driver(input_file = input_file, 
                                        run_name="test",
                                        run_dir=walker_dir,
                                        verbose=True,
                                        meta=meta)
md.add_coordinates_file(source=initial_structure, dest="data.lammps")
md.add_coordinates_file(source=initial_structure, dest="reference_structure.pdb")
md.template_input_script({"${MODEL_NEQUIP}": ml_model,
                            "${SEED}": "42"})
md.add_aux_files(source=plumed_file, dest="plumed.dat")
md.set_enhanced_sampler(ml)
md.run(dry_run=True)

