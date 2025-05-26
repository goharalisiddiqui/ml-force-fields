from time import sleep

def wait_for_runs(runs):
    for run in runs:
        while run.is_job_running():
            sleep(5)