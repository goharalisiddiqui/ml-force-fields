from ase import Atoms, io
from numpy import array

# Read PDB file
atoms = io.read('input/pdcage_distorted.pdb')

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

# Write XYZ file
io.write('input/pdcage_distorted.xyz', structure)
