import os
import sys
from time import sleep
# Add the path to the engine module to the system path
sys.path.append(os.path.join(os.path.dirname(__file__), 'drivers'))
sys.path.append(os.path.join(os.path.dirname(__file__), 'utils'))
sys.path.append(os.path.join(os.path.dirname(__file__), 'modules'))

from activelearning import ActiveLearningIteration

# Create an ActiveLearning object
root_dir = os.path.abspath("./runs")
run_name = "test_run"
max_iterations = 10

for it in range(max_iterations):
    iter_name = f"iter{it}"
    iteration = ActiveLearningIteration(root_dir, run_name, iter_name, verbose=True)
    iteration.set_dftengine("cp2k", replicas=3)
    iteration.set_mlengine("nequip")
    iteration.set_mdengine("lammps", replicas=3)
    if not iteration.run_ready():
        raise ValueError(f"Active Learning {iter_name}: Error setting up iteration {it}.")
    if not iteration.execute():
        raise ValueError(f"Active Learning {iter_name}: Error running iteration {it}.")
    print(f"Active Learning {iter_name}: Completed iteration {it+1}/{max_iterations}")

    

