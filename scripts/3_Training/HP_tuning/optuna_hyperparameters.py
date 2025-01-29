#!/mnt/projects/sne_students/B2024-GS-Anis-MLFFs_for_MOF_Applications/.venv/bin/python
import optuna
import os
import subprocess
from nequip_config import length_dataset, write_configuration_file

def objective(trial):
    # Hyperparameters studied
    lr = trial.suggest_categorical('lr', [0.005, 0.01]) 
    r_max = trial.suggest_categorical('r_max', [3.0, 5.0])
    l_max = trial.suggest_categorical('l_max', [1, 2])
    batch_size = trial.suggest_categorical('batch_size', [3, 5])
    
    # Create a directory for every trial
    trial_directory = f"Hyperparameters/trial_{trial.number}"
    os.makedirs(trial_directory)

    configuration_template_path = "Hyperparameters/tuning_template.yaml"
    output_path = f"{trial_directory}/tuning.yaml"
    log_path = f"{trial_directory}/trial_{trial.number}/log"
    result_path = f"{trial_directory}/results.txt"

    # Define the replacements
    replacements = {}
    replacements["{DATA_DIR}"] = f"{trial_directory}"
    replacements["{RUN_NAME}"] =  f"trial_{trial.number}"
    replacements["{TRAIN_DATA_SET}"] = "Hyperparameters/train.xyz"
    replacements["{VALIDATION_DATA_SET}"] = "Hyperparameters/validate.xyz"
    replacements["{TRAIN_LENGTH}"] = str(length_dataset("Hyperparameters/train.xyz"))
    replacements["{VALIDATE_LENGTH}"] =  str(length_dataset("Hyperparameters/validate.xyz"))
    replacements["{BATCH_SIZE}"] = str(batch_size)
    replacements["{CUTOFF_RADIUS}"] = str(r_max)
    replacements["{LR}"] = str(lr)
    replacements["{MAX_IRREP}"] = str(l_max)

    # Write the configuration file for every trial
    write_configuration_file(configuration_template_path, output_path, replacements)

    # Perform the training
    subprocess.run(["srun", "nequip-train", output_path], capture_output=True, text=True)

    # Extract the validation loss of the best model from the log file
    with open(log_path, 'r') as f:
        lines = f.readlines()

    best_model_loss = None
    
    # Reverse the file to get the last occurence of Best model
    lines = list(reversed(lines))
    for i in range(len(lines)):
        if "! Best model" in lines[i]:
            # Extract the value from the line
            best_model_loss = float(lines[i].split()[4])
            break
    
    # Save the hyperparameters and the validation loss in a file
    with open(result_path, 'w') as f:
        f.write(f"The hyperparameters used are : LR = {lr}, batch size = {batch_size}, cutoff radius = {r_max}, l_max = {l_max}\nThe lowest validation loss is: {best_model_loss}")
        
    return best_model_loss

search_space = {
    'lr': [0.005, 0.01],
    'batch_size': [3, 5],
    'r_max': [3.0, 5.0],
    'l_max': [1,2]
}

sampler = optuna.samplers.GridSampler(search_space)

study = optuna.create_study(sampler=sampler, direction='minimize')

study.optimize(objective, n_trials=2)

# Write the best hyperparameters and the lowest validation loss
final_result = "Hyperparameters/best_hyperparameters.txt"
with open(final_result, 'w') as f:
    f.write(f"Best set of hyperparameters: {study.best_params}\n")
    f.write(f"Lowest validation loss achieved: {study.best_value}")
