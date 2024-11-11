#!/mnt/projects/sne_students/B2024-GS-Anis-MLFFs_for_MOF_Applications/.venv/bin/python
import argparse

def write_configuration_file(training_template_path, output_path, replacements):
    # Read the training template
    with open(training_template_path, 'r') as f:
        training_template = f.read()

    # Replace the placeholders
    for key, value in replacements.items():
        training_template = training_template.replace(key,value)

    # Write NequIP configuration file
    with open(output_path, 'w') as f:
        f.write(training_template)

def length_dataset(dataset_path):
    # Count the number of structures
    with open(dataset_path, 'r') as f:
        data = f.read()
        length = data.count("Lattice")
        return length

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description='Create NequIP configuration file')
    parser.add_argument('-f', required=True, dest="iteration_directory", type=str, help='Iteration directory')
    parser.add_argument('-t', required=False, default="input/training_template.yaml", dest="template", type=str, help='Template file of the configuration')
    parser.add_argument('-s', required=False, default="unknown", dest="system_name", type=str, help='System name.')
    args = parser.parse_args()

    iteration_directory = args.iteration_directory
    training_template_path = args.template
    output_path = f"{iteration_directory}/nequip_config.yaml"
    system_name = args.system_name

    # Define the replacements
    replacements = {}
    replacements["{DATA_DIR}"] = f"{iteration_directory}"
    replacements["{RUN_NAME}"] = f"{system_name}-nequip"
    replacements["{TRAIN_DATA_SET}"] = f"{iteration_directory}/train.xyz"
    replacements["{VALIDATION_DATA_SET}"] = f"{iteration_directory}/validate.xyz"
    replacements["{TRAIN_LENGTH}"] = str(length_dataset(f"{iteration_directory}/train.xyz"))
    replacements["{VALIDATE_LENGTH}"] =  str(length_dataset(f"{iteration_directory}/validate.xyz"))

    write_configuration_file(training_template_path, output_path, replacements)