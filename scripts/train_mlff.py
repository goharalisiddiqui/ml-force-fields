import sys
import os
import yaml
import argparse

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from mlff_framework.modules.single_mlff import TrainMLFF

AUTH_FILE = None#os.environ.get('AUTH_FILE', None)

parser = argparse.ArgumentParser(description='Train MLFF model.')
parser.add_argument('--config', type=str, default='config-md.yaml',
                    help='Path to the configuration YAML file.')
args = parser.parse_args()

config_file = args.config

config  = yaml.safe_load(open(config_file, 'r'))

run_config = {}

run_config['system_name'] = config.get('system_name', None)
if run_config['system_name'] is None:
    raise ValueError("system_name must be specified in config-mlff.yaml")
run_config['run_name'] = config.get('run_name', 'Unnamed_run')
run_config['module'] = config.get('module', 'nequip')

cfd = os.path.dirname(os.path.dirname(__file__))
run_config['input_root'] = config.get('input_root', cfd + f"/input")
run_config['run_root'] = config.get('run_root', cfd + "/train_runs")

run_config['structures'] = config.get('structures', [])
if len(run_config['structures']) == 0:
    raise ValueError("At least one training structure must be provided in config.")
run_config['input_filename'] = config.get('input_filename', None)
if run_config['input_filename'] is None:
    raise ValueError("input_filename must be specified in config.")


run_config['settings'] = config.get('settings', {})
run_config['verbose'] = config.get('verbose', True)
run_config['additional_files'] = config.get('additional_files', [])
run_config['external_files'] = config.get('external_files', {})
run_config['copy_directories'] = config.get('copy_directories', {})
run_config['slurm_settings'] = config.get('slurm_settings', {})
run_config['slurm_preamble'] = config.get('slurm_preamble', [])
run_config['mlff_config'] = config.get('mlff_config', {})
run_config['data_filter'] = config.get('data_filter', {})

mod = TrainMLFF(**run_config)

mod.execute(dry_run=config.get('dry_run', False))


    

