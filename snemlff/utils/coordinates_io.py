import os
from ase import Atoms
from ase.io import read as ase_read
from ase.io import write as ase_write
from ase.io.lammpsdata import write_lammps_data
from ase.io.proteindatabank import write_proteindatabank
from ase.io.gromacs import read_gromacs
from ase.io.extxyz import write_extxyz
from ase.io.xyz import write_xyz
from io import StringIO
from numpy import array,squeeze


def any_to_ase(file, extra_info=None):
    if not os.path.exists(file):
        raise FileNotFoundError(f"File {file} not found.")
    if file.endswith(".pdb"):
        return pdb_to_ase(file)
    elif file.endswith(".xyz"):
        return xyz_to_ase(file)
    elif file.endswith(".gro"):
        return gro_to_ase(file)
    elif file.endswith(".lammps"):
        return lammpsdata_to_ase(file, extra_info)
    elif file.endswith(".dump"):
        return lammpsdump_to_ase(file, extra_info)
    else:
        raise ValueError(f"File format not recognized for {file}")

def add_extra_information_to_ase(atoms, extra_info):
    if isinstance(atoms, list):
        for atom in atoms:
            if "cell" in extra_info and extra_info["cell"] is not None:
                atom.set_cell(extra_info["cell"])
            if "pbc" in extra_info and extra_info["pbc"] is not None:
                atom.set_pbc(extra_info["pbc"])
    else:
        if "cell" in extra_info and extra_info["cell"] is not None:
            atoms.set_cell(extra_info["cell"])
        if "pbc" in extra_info and extra_info["pbc"] is not None:
            atoms.set_pbc(extra_info["pbc"])
    return atoms

def lammpsdata_to_ase(lammps_file, extra_info=None, start=0, stop=0, step=1):
    if not os.path.exists(lammps_file):
        raise FileNotFoundError(f"File {lammps_file} not found.")
    frame = ase_read(lammps_file, format="lammps-data", index=f'{start}:{'' if stop == 0 else stop}:{step}', **extra_info if extra_info is not None else {})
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

def lammpsdump_to_ase(traj_file, extra_info=None, start=0, stop=0, step=1):
    if not os.path.exists(traj_file):
        raise FileNotFoundError(f"File {traj_file} not found.")
    return ase_read(traj_file, format="lammps-dump-text", index=f'{start}:{'' if stop == 0 else stop}:{step}', **extra_info if extra_info is not None else {})

def pdb_to_ase(pdb_file, cell = None, pbc = None, start=0, stop=0, step=1):
    if not os.path.exists(pdb_file):
        raise FileNotFoundError(f"File {pdb_file} not found.")
    structures = ase_read(pdb_file, format="proteindatabank", index=f'{start}:{'' if stop == 0 else stop}:{step}')
    return add_extra_information_to_ase(structures, {"cell": cell, "pbc": pbc})

def ase_to_pdb(atoms):
    ofile = StringIO()
    write_proteindatabank(ofile, atoms)
    return ofile.getvalue()

def xyz_to_ase(xyz_file, cell = None, pbc = None, start=0, stop=0, step=1):
    if not os.path.exists(xyz_file):
        raise FileNotFoundError(f"File {xyz_file} not found.")
    structures = ase_read(xyz_file, format="extxyz", index=f'{start}:{'' if stop == 0 else stop}:{step}')
    return add_extra_information_to_ase(structures, {"cell": cell, "pbc": pbc})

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


def gro_to_ase(gro_file, cell = None, pbc = None):
    if not os.path.exists(gro_file):
        raise FileNotFoundError(f"File {gro_file} not found.")
    structures = read_gromacs(gro_file)
    structures = [structures]
    return add_extra_information_to_ase(structures, {"cell": cell, "pbc": pbc})