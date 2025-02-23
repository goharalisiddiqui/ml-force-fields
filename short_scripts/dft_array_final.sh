#! /bin/bash

ls -d $PWD/$1/* | xargs -I {} python short_scripts/cp2k_extract_fe.py -i {}/structure.xyz -o {}/final_structure.xyz -l {}/cp2k.out