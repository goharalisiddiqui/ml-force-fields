#! /bin/bash

ls -d $PWD/$1/* | xargs -I {} python short_scripts/orca_extract_fe.py -i {}/structure.xyz -o {}/final_structure.xyz -l {}/orca.out