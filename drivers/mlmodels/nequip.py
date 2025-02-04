import warnings
import yaml
from driverutils.slurm import slurm_driver
from io_coordinates import *


import os
from os.path import exists, isdir

SERIALIZED_MODEL_FILENAME = "mlff_deployed.pth"

class nequip_driver:
    def __init__(self, base_config, run_dir, run_name, train_data=None, val_data=None, verbose=False, meta={}):
        assert None not in [base_config, run_dir, run_name], "base_config, run_dir, and run_name must be provided"
        assert run_dir.startswith('/'), "run_dir must be an absolute path"
        assert run_name, "run_name must be a non-empty string"
        assert base_config.startswith('/'), "base_config must be given in an absolute path"
        assert exists(base_config), f"base_config {base_config} does not exist. Please provide a valid path (use absolute path)."
        assert base_config.endswith(".yaml"), f"base_config {base_config} must be in .yaml format"
        
        if isdir(run_dir):
            raise ValueError(f"run_dir {run_dir} already exists")
        
        self.base_config = base_config
        self.run_dir = run_dir
        self.run_name = run_name
        
        self.config = {'include_file_as_baseline_config': base_config}
        self.config['root'] = run_dir
        self.config['run_name'] = run_name
        self.config['dataset_file_name'] = 'train_data.xyz'
        if 'specorder' in meta.keys():
            spec_dict = {}
            for ind,value in enumerate(meta['specorder']):
                spec_dict[value] = ind
            self.config['specorder'] = spec_dict
        
        self.train_data = []
        self.slurm_job = None
        self.status = "INITIALIZED"
        self.verbose = verbose
        
    def run_ready(self):
        ready = True
        ready = ready and exists(self.base_config)
        ready = ready and exists(self.run_dir)
        ready = ready and self.run_name is not None
        ready = ready and len(self.train_data) > 2
        ready = ready and self.status in ["INITIALIZED", "CREATED"]
        
        return ready
    
    def create_run_dir(self):
        if self.run_dir is None:
            raise ValueError(f"NEQUIP {self.run_name}: Run directory not set.")
        if exists(self.run_dir):
            raise ValueError(f"NEQUIP {self.run_name}: Run directory {self.run_dir} already exists.")
        os.makedirs(self.run_dir)
        print(f"NEQUIP {self.run_name}: Created run directory {self.run_dir}") if self.verbose else None
        self.status = "CREATED"
    
    def config_update(self, entries: dict):
        self.config.update(entries)
        
    def set_train_dataset(self, train_data_file):
        assert exists(train_data_file), f"train_data_file {train_data_file} does not exist. Please provide a valid path (use absolute path)."
        assert train_data_file.endswith(".xyz"), f"train_data_file {train_data_file} must be in .xyz format"
        
        self.config['dataset_file_name'] = train_data_file
    
    def add_training_frame(self, frame_file):
        assert exists(frame_file), f"frame_file {frame_file} does not exist. Please provide a valid path (use absolute path)."
        assert frame_file.endswith(".xyz"), f"frame_file {frame_file} must be in .xyz format"
        
        self.train_data.append(frame_file)
        
    def train(self):
        if self.status == "INITIALIZED":
            self.create_run_dir()
        if not self.status == "CREATED":
            print(f"NEQUIP {self.run_name}: Running already. Skipping.") if self.verbose else None
            return
        assert self.run_ready(), f"NEQUIP {self.run_name}: Run not ready. Please check the configuration."
        with open(f"{self.run_dir}/run_config.yaml", 'w') as f:
            yaml.dump(self.config, f, default_flow_style=False)
        print(f"NEQUIP {self.run_name}: Wrote run config to {self.run_dir}/run_config.yaml") if self.verbose else None
        
        with open(f"{self.run_dir}/train_data.xyz", 'w') as dataf:
            for frame_file in self.train_data:
                with open(frame_file, 'r') as framef:
                    read_data = framef.read()
                    dataf.write(read_data)
        
        self.slurm_job = slurm_driver(self.run_name, self.run_dir,
                                              partition="wom", time="12:00:00", mem="24G")
        self.slurm_job.add_config("gres", "gpu:1")
        file_dir = os.path.dirname(os.path.realpath(__file__))
        venv_activate = os.path.join(file_dir, "../../.venv/bin/activate")
        venv_activate = os.path.abspath(venv_activate)
        self.slurm_job.add_command("source {}".format(venv_activate))
        self.slurm_job.add_command("srun nequip-train --warn-unused run_config.yaml || exit 1")
        self.slurm_job.add_command(f"nequip-deploy build --train-dir ./{self.run_name} {SERIALIZED_MODEL_FILENAME} || exit 1")
        self.slurm_job.write_slurm()
        
        job_id = self.slurm_job.submit_slurm()
        print(f"NEQUIP {self.run_name}: Submitted NEQUIP job with job ID {job_id}") if self.verbose else None
    
    def check_status(self):
        if self.slurm_job is None:
            return self.status
        self.status = self.slurm_job.check_status()
        return self.status
    
    def is_job_running(self):
        return self.check_status() in ["PENDING", "RUNNING", "COMPLETING"]
    
    def get_serialized_model_file(self, complete_check=True):
        if complete_check:
            if self.status != "COMPLETED":
                raise ValueError(f"NEQUIP {self.run_name}: Model not yet completed. Current status: {self.status}")
        return os.path.join(self.run_dir, SERIALIZED_MODEL_FILENAME)
    
    def get_train_data_file(self):
        train_data = os.path.join(self.run_dir, "train_data.xyz")
        if not exists(train_data):
            raise ValueError(f"NEQUIP {self.run_name}: Training data {train_data} does not exist.")
        return train_data

        
        
        