from ase.io import read
from pymatgen.io.cp2k.outputs import Cp2kOutput
from numpy import array
from ase.io.extxyz import write_xyz

def modify_lattice_line(path_dataset, path_temp_dataset):
    temp_dataset_file = open(path_temp_dataset,"r")
    final_dataset_file = open(path_dataset, "w")
    lines = temp_dataset_file.readlines()
    for line in lines:
        if line.startswith("Properties"):
            elements = line.split()
            #Extract total energy value
            energy = elements[4].split("=")
            #Modify the lattice line
            final_dataset_file.write(f"Lattice=\"36.0 0.0 0.0 0.0 36.0 0.0 0.0 0.0 36.0\" Properties=species:S:1:pos:R:3:forces:R:3 total_energy={energy[1]} pbc=\"F F F\"\n")
        else:
            final_dataset_file.write(line)
    temp_dataset_file.close()
    final_dataset_file.close()

def extract_dataset(path_dft, path_positions, path_final_output, i):
    file_pos = open(path_positions, "r")
    #Read the structure
    atoms = read(path_positions, index = i)
    #Extract the forces and the energy from the DFT data
    output = Cp2kOutput(path_dft)
    output.parse_energies()
    output.parse_forces()
    forces_array = array(output.data['forces'][i])  
    energy = output.data['total_energy'][i] 
    #Write the output to the file
    atoms.info["total_energy"] = energy
    atoms.set_array("forces", forces_array)
    del atoms.calc
    write_xyz(
        path_final_output,
        atoms,
        columns=["symbols", "positions", "forces"],
        append=True,
    )
    file_pos.close()

def main():
    path_dft = "aimd/output.out"
    path_positions = "aimd/Pdcage_aimd-pos-1.xyz"
    path_temp_dataset = "aimd/temp_dataset.xyz"
    path_dataset = "aimd/dataset_aimd.xyz"

    #Create the dataset
    for i in range(1001):
        extract_dataset(path_dft, path_positions, path_temp_dataset, i)
    for i in range(1001):
        modify_lattice_line(path_dataset, path_temp_dataset)

if __name__ == "__main__":
    main()

