import pandas as pd
import matplotlib.pyplot as plt
from tsmoothie.smoother import *

import sys

def read_data(cage, charge, solv):

    ffs = ['oldFF', 'newFF', 'VNFF']
    dfs_global = {}

    for ff in ffs:
        print(f'\t- Reading {cage}_{ff}_{charge}_{solv}\n')
        folder = f'MD_{cage}_{ff}_{charge}_{solv}'

        # Dict of the cage names for the csv file name
        cage_name = {'endoC':'CEC_BFF', 'endoN':'CEN_BFF'}

        # Initialise temporal array of dfs for the ff
        dfs_ff = {}    
        
        for run in range(1, 5):
            csv_name = f'{cage_name[cage]}_md_{run:02}_data.csv'
            df_tmp = pd.read_csv(f'{folder}/{csv_name}')
            df_tmp['time(ns)'] = df_tmp.index / 400
            dfs_ff[run]= df_tmp
        
        dfs_global[ff] = dfs_ff

    return dfs_global


def plot_data(dfs, cage, charge, solv):
    fig, ax = plt.subplots(4, 3, figsize=(18,8))
    colors = {
            'NBO_oldFF':'#44B0F3','ESP_oldFF':'#F5CCD0','RESP_oldFF':'#F7B087', 'MUL_oldFF':'#9fc131',
            'NBO_newFF':'#0b71b0','ESP_newFF':'#db707a','RESP_newFF':'#eb9361', 'MUL_newFF':'#80871D',
             'NBO_VNFF':'#042940', 'ESP_VNFF':'#ab2330', 'RESP_VNFF':'#803308',  'MUL_VNFF':'#4A440D'
            }

    locs = {'oldFF':0, 'newFF':1, 'VNFF':2}
    ffs = ['oldFF', 'newFF', 'VNFF']

    fig_name = f'MD_{cage}_{charge}_{solv}'

    for ff in ffs:
        print(f'\t- Plotting {ff}')
        loc = locs[ff]
        colortag = f'{charge}_{ff}'
        col_name = f'{charge}_{solv}_{ff}_angles'

        for run in range(1,5):
            label = f'run{run:02}'
            time = dfs[ff][run]['time(ns)']
            col = dfs[ff][run][f'{col_name}']
            col_smooth = smooth_col(col)

            a = ax[run-1][loc]

            a.plot(time, col,        color='#e5e5e5', zorder=1)
            a.plot(time, col_smooth, color=colors[colortag], label=label, zorder=2)

            a.axhline(60, color='k', linestyle=(0, (5, 10)), zorder=2, lw=0.75)
            a.axhline(80, color='k', linestyle=(0, (5, 5)), zorder=2, lw=0.75)
            a.axhline(100, color='k', linestyle=(0, (5, 5)), zorder=2, lw=0.75)
            a.axhline(120, color='k', linestyle=(0, (5, 10)), zorder=2, lw=0.75)

            a.set_ylim(40,140)
            a.set_xlim(0,100)
            a.legend(loc='upper right', frameon=False, bbox_to_anchor=(1, 1.2))
            a.set_ylabel('Angle (degrees)')
            a.spines[['top','right']].set_visible(False)
            if run-1 != 3:
                a.spines['bottom'].set_visible(False)
                a.set_xticks([])
            if loc != 0:
                a.set_ylabel('')

        ax[-1][loc].set_xlabel('MD time (ns)')
        ax[0][loc].set_title(f'{charge} {ff} {solv.upper()}', pad=20, fontweight='bold')

    fig.tight_layout()
    fig.savefig(f'{fig_name}.png', format='png')
    fig.savefig(f'{fig_name}.svg', format='svg')

def smooth_col(col):
    smoother = ConvolutionSmoother(window_len=100, window_type='ones')
    col_smooth = smoother.smooth(col).smooth_data[0]

    return col_smooth

def main():
    """Main function to execute the script."""
    if len(sys.argv) < 2:
        print("Usage: python script.py <data_file>")
        return
    
    cage = sys.argv[1]
    charge = sys.argv[2]

    print('Start reading data:')
    dfs_water = read_data(cage, charge, 'water')
    dfs_dmso  = read_data(cage, charge, 'dmso')

    print('Start plottin data:')
    plot_data(dfs_water,cage, charge, 'water')
    plot_data(dfs_dmso,cage, charge, 'dmso')

if __name__ == "__main__":
    main()

