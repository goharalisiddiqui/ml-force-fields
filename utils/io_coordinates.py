import os
from ase import Atoms
from ase.io import read as ase_read
from ase.io import write as ase_write
from ase.io.lammpsdata import write_lammps_data
from ase.io.proteindatabank import write_proteindatabank
from ase.io.extxyz import write_extxyz
from ase.io.xyz import write_xyz
from io import StringIO
from numpy import array,squeeze

def lammpsdata_to_ase(lammps_file, extra_info=None):
    if not os.path.exists(lammps_file):
        raise FileNotFoundError(f"File {lammps_file} not found.")
    frame = ase_read(lammps_file, format="lammps-data", index=':', **extra_info if extra_info is not None else {})
    return frame

def ase_to_lammpsdata(atoms, extra_info=None):
    ofile = StringIO()
    if extra_info is None:
        write_lammps_data(ofile, atoms)
    else:
        if "specorder" not in extra_info:
            print("UTILS: Warning: specorder not found in extra_info. Writing LAMMPS data file without spec_order. This can lead to discrepancies in the atom order.")
        write_lammps_data(ofile, atoms, **extra_info)
    return ofile.getvalue()

def lammpsdump_to_ase(traj_file, extra_info=None):
    if not os.path.exists(traj_file):
        raise FileNotFoundError(f"File {traj_file} not found.")
    return ase_read(traj_file, format="lammps-dump-text", index=':', **extra_info if extra_info is not None else {})

def pdb_to_ase(pdb_file, cell = None, pbc = None):
    if not os.path.exists(pdb_file):
        raise FileNotFoundError(f"File {pdb_file} not found.")
    structures = ase_read(pdb_file, format="proteindatabank", index=':')
    if cell is not None:
        if isinstance(structures, list):
            for structure in structures:
                structure.set_cell(cell)
        else:
            structures.set_cell(cell)
    if pbc is not None:
        if isinstance(structures, list):
            for structure in structures:
                structure.set_pbc(pbc)
        else:
            structures.set_pbc(pbc)
    return structures

def ase_to_pdb(atoms):
    ofile = StringIO()
    write_proteindatabank(ofile, atoms)
    return ofile.getvalue()

def xyz_to_ase(xyz_file):
    if not os.path.exists(xyz_file):
        raise FileNotFoundError(f"File {xyz_file} not found.")
    return ase_read(xyz_file, format="extxyz", index=':')

def ase_to_xyz(atoms, extxyz=True):
    ofile = StringIO()
    if isinstance(atoms, list):
        if extxyz:
            write_extxyz(ofile, atoms)
        else:
            write_xyz(ofile, atoms)
    else:
        if extxyz:
            write_extxyz(ofile, [atoms])
        else:
            write_xyz(ofile, [atoms])
    return ofile.getvalue()