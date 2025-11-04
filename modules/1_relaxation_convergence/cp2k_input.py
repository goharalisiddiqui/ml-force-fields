import argparse

def update_cp2k_input(input_template_path, output_path, replacements):
    # Read the input template file
    with open(input_template_path, 'r') as f:
        input_template = f.read()

    # Replace the placeholders
    for key, value in replacements.items():
        input_template = input_template.replace(key,value)

    # Write the Cp2k input file
    with open(output_path, 'w') as f:
        f.write(input_template)

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description='Create CP2K input file')
    # Run name
    parser.add_argument('-r', dest="run_name", required=True)
    # Number of walkers
    parser.add_argument('-w', dest="n_walkers", type=int, required=True)
    # When dealing with DFT calculations inside the iterations
    parser.add_argument('-n', dest="iteration_number", required=True)
    # When dealing with DFT calculations of initial or distorted configurations (Path)
    parser.add_argument('-p', dest="dft_directory")
    # Treated as string
    parser.add_argument('-c', dest="convergence_threshold", default="1e-03", type=str)

    args = parser.parse_args()

    run_name = args.run_name
    iteration_number = args.iteration_number
    convergence_threshold = args.convergence_threshold
    dft_directory = args.dft_directory
    walkers = args.n_walkers
    input_template_path = "input/Pd_cage.inp"

    # Define the replacements
    replacements = {}
    replacements["{X_LATTICE_VECTOR}"] = "36.0 0.0 0.0"
    replacements["{Y_LATTICE_VECTOR}"] = "0.0 36.0 0.0"
    replacements["{Z_LATTICE_VECTOR}"] = "0.0 0.0 36.0"
    replacements["{EPS_SCF}"] = convergence_threshold


    if dft_directory is not None:
        replacements["{STRUCTURE_FILE}"] = f"{dft_directory}/structure.xyz"
        update_cp2k_input(input_template_path, f"{dft_directory}/Pd_cage.inp", replacements)

    else:
        iteration_directory = f"runs/{run_name}/{iteration_number}"
        # Loop through all MD simulations' directories
        for i in range(walkers):
            output_path = f"{iteration_directory}/{i}/Pd_cage.inp"
            replacements["{STRUCTURE_FILE}"] = f"{iteration_directory}/{i}/structure.xyz"
            update_cp2k_input(input_template_path, output_path, replacements)
