from ase import Atoms, io
from numpy import array

# Read XYZ file
atoms = io.read('input/initial_structure.xyz')

# Extract data
chemical_symbols = atoms.get_chemical_symbols()
atomic_positions = atoms.get_positions()

unit_cell = array([[36.0, 0.0, 0.0], [0.0, 36.0, 0.0], [0.0, 0.0, 36.0]])

# Create structure
structure = Atoms(
    cell = unit_cell,
    pbc = [False, False, False],
    symbols = chemical_symbols,
    positions = atomic_positions,
)

# Write PDB file
io.write('input/initial_structure.pdb', structure)
