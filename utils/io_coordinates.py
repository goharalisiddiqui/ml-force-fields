import os
from ase import Atoms
from ase.io import read as ase_read
from ase.io import write as ase_write
from ase.io.lammpsdata import write_lammps_data
from ase.io.proteindatabank import write_proteindatabank
from ase.io.extxyz import write_extxyz
from io import StringIO
from numpy import array,squeeze

def lammpsdata_to_ase(lammps_file):
    if not os.path.exists(lammps_file):
        raise FileNotFoundError(f"File {lammps_file} not found.")
    return ase_read(lammps_file, format="lammps-data", index=':')

def ase_to_lammpsdata(atoms, extra_info=None):
    ofile = StringIO()
    if extra_info is None:
        write_lammps_data(ofile, atoms)
    else:
        if "specorder" not in extra_info:
            print("UTILS: Warning: specorder not found in extra_info. Writing LAMMPS data file without spec_order. This can lead to discrepancies in the atom order.")
        write_lammps_data(ofile, atoms, **extra_info)
    return ofile.getvalue()

def lammpsdump_to_ase(traj_file):
    if not os.path.exists(traj_file):
        raise FileNotFoundError(f"File {traj_file} not found.")
    return ase_read(traj_file, format="lammps-dump-text", index=':')

def pdb_to_ase(pdb_file):
    if not os.path.exists(pdb_file):
        raise FileNotFoundError(f"File {pdb_file} not found.")
    structures = ase_read(pdb_file, format="proteindatabank", index=':')
    trajectory = []
    for structure in structures:
        cell = structure.get_cell()
        if cell is None or (cell == 0).all():
            cell = array([[36.0, 0.0, 0.0], [0.0, 36.0, 0.0], [0.0, 0.0, 36.0]]) # FIXME: Hardcoded cell size
        pbc = structure.get_pbc()
        if pbc is None:
            structure.set_pbc([False, False, False])
        symbols = structure.get_chemical_symbols()
        positions = structure.get_positions()
        structure = Atoms(
            cell = cell,
            pbc = pbc,
            symbols = symbols,
            positions = positions
        )
        trajectory.append(structure)
    return trajectory

def ase_to_pdb(atoms):
    ofile = StringIO()
    write_proteindatabank(ofile, atoms)
    return ofile.getvalue()

def xyz_to_ase(xyz_file):
    if not os.path.exists(xyz_file):
        raise FileNotFoundError(f"File {xyz_file} not found.")
    return ase_read(xyz_file, format="extxyz", index=':')

def ase_to_xyz(atoms):
    ofile = StringIO()
    if isinstance(atoms, list):
        write_extxyz(ofile, atoms)
    else:
        write_extxyz(ofile, [atoms])
    return ofile.getvalue()