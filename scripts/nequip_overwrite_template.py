#!/mnt/projects/sne_students/I2024-GS-Steffen-MLFF/.venv/bin/python

#open the UiO66.inp file in the directory that was passed as -d flag

import argparse
import re
import os

if __name__ == "__main__":
    parser = argparse.ArgumentParser(prog="NequipTemplate",description='Setup the Nequip config.yaml for the initial configurations.')
    parser.add_argument('-d', "--directory",dest="iteration_directory",help="Defines the directory where the initial configurations are stored.")
    parser.add_argument('-c',"--config_file", dest="config_file", type=str)
    args = parser.parse_args()

    iteration_dir = args.iteration_directory
    config_file = args.config_file 

    #open the train set file and count how many configurations there are
    #this is bad implementation, should be addressed by writing a metadata file
    with open(f"{iteration_dir}/train.xyz","r") as train_file:
        train_length = train_file.read().count("Lattice")
        
    with open(f"{iteration_dir}/validate.xyz","r") as validate_file:
        validate_length = validate_file.read().count("Lattice")  

    prod_name = os.getcwd().split("/")[-1]
    with(open(config_file,"r")) as input_file:
        data = input_file.read()

        # DATA_DIR RUN_NAME TRAIN_DATA_SET VALIDATION_DATA_SET  LENGTH_TRAIN_SET LENGTH_VAL_SET 
        data = re.sub(r"DATA_DIR",f"{iteration_dir}",data)
        data = re.sub(r"RUN_NAME",f"{prod_name}-{iteration_dir}",data)
        data = re.sub(r"TRAIN_DATA_SET",f"{iteration_dir}/train.xyz",data)
        data = re.sub(r"VALIDATION_DATA_SET",f"{iteration_dir}/validate.xyz",data)
        data = re.sub(r"LENGTH_TRAIN_SET",f"{train_length}",data)
        data = re.sub(r"LENGTH_VAL_SET",f"{validate_length}",data)
        
        with(open(f"{args.iteration_directory}/nequip_config.yaml","w")) as output_file:
            output_file.write(data)