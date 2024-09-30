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
    parser.add_argument('-n', dest="iteration_number")
    args = parser.parse_args()

    iteration_number = args.iteration_number
    iteration_directory = f"runs/{iteration_number}"
    training_template_path = "input/training_template.yaml"
    output_path = f"{iteration_directory}/nequip_config.yaml" 

    # Define the replacements
    replacements = {}
    replacements["{DATA_DIR}"] = f"{iteration_directory}"
    replacements["{RUN_NAME}"] = f"PalladiumCage-{iteration_number}"
    replacements["{TRAIN_DATA_SET}"] = f"{iteration_directory}/train.xyz"
    replacements["{VALIDATION_DATA_SET}"] = f"{iteration_directory}/validate.xyz"
    replacements["{TRAIN_LENGTH}"] = str(length_dataset(f"{iteration_directory}/train.xyz"))
    replacements["{VALIDATE_LENGTH}"] =  str(length_dataset(f"{iteration_directory}/validate.xyz"))

    write_configuration_file(training_template_path, output_path, replacements)