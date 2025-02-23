import os
import sys
# Add the path to the my modules so all scripts can import them
sys.path.append(os.path.join(os.path.dirname(__file__), 'drivers'))
sys.path.append(os.path.join(os.path.dirname(__file__), 'utils'))
sys.path.append(os.path.join(os.path.dirname(__file__), 'modules'))

from singledft import SingleDFT

AUTH_FILE = None#os.environ.get('AUTH_FILE', None)

meta = {}
meta["specorder"] = ["H", "C", "Pd", "N"]
meta["cp2k_EPS_SCF"] = 1.0E-6

dfta_module = SingleDFT(system_name='Pd-cage-endoC',
                           run_name='Pdcage-endoC_singledft',
                           verbose=True,
                           module= 'orca',
                           input_filename='orca.in',
                           push_notification_credentials_file=AUTH_FILE,
                           meta=meta)
dfta_module.execute()



    

