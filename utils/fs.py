import shutil
import os

def backup_move(entity):
    i = 1
    while os.path.exists(entity + f".bak{i}"):
        i += 1
    backup = entity + f".bak{i}"
    shutil.move(entity, backup)
    
    