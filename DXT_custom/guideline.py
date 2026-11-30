import sys as _sys, os as _os
_sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
from config import ship_status, OUT_DIR, CACHE_DIR, CSV_DIR, COORD_PORT_DIR, SIMSET_DIR, POST_DIR, LEGACY_DIR  # DXT_custom: 出力先・対象船

import numpy as np
import pandas as pd
import matplotlib as mpl
import shutil
import os
import glob
import tqdm
from pathlib import Path
import matplotlib.pyplot as plt
from matplotlib import gridspec
import math
import datetime
import matplotlib.cm as cm
import matplotlib.patches as patches
import seaborn as sns
from scipy import interpolate


plt.rcParams['font.family']       = 'Times New Roman'
plt.rcParams['xtick.direction']   = 'in'
plt.rcParams['ytick.direction']   = 'in'
plt.rcParams['xtick.major.width'] = 1.0
plt.rcParams['ytick.major.width'] = 1.0
plt.rcParams['mathtext.fontset']  = 'stix'
plt.rcParams['font.size']         = 15
plt.rcParams['axes.linewidth']    = 1.0
plt.rcParams["legend.framealpha"] = 1.0

###2023/05/23 追記設定
plt.rcParams["xtick.minor.visible"] = True  #x軸補助目盛りの追加
plt.rcParams["ytick.minor.visible"] = True  #y軸補助目盛りの追加
plt.rcParams['xtick.top'] = True  #x軸の上部目盛り
plt.rcParams['ytick.right'] = True  #y軸の右部目盛り
#凡例設定
plt.rcParams["legend.fancybox"] = False  # 丸角OFF
plt.rcParams["legend.framealpha"] = 1  # 透明度の指定、0で塗りつぶしなし
plt.rcParams["legend.edgecolor"] = 'black'  # edgeの色を変更
plt.rcParams["legend.markerscale"] = 5 #markerサイズの倍率

from input_data import INPUT_DATA2
from ports import *
from config import ship_status
from analysis_utils import INTERPOLATE, distance, speed_integral, SPEED_AVE_SD, exp_fit

from analysis_utils import kts2mps, mps2kts

### input target files extracted by DXT.py
## Output switch
timeline_SW = 0 # 0:ON, 1:OFF
pdf_SW      = 0 # 0:ON, 1:OFF
X_axis_SW   = 2 # 1: path length, 2: distace from beathing point
match_SW    = 1 # 0:ON, 1:OFF
target_port = overall
DIR = os.path.dirname(__file__)
dirname = CSV_DIR + '/'
# files = glob.glob(dirname + '*' + 'beathing' + '*' + '.csv')
if target_port == overall:
    files = glob.glob(dirname + 'target/*' + '.csv')
else:
    files = glob.glob(dirname + target_port.name + '/*' + '.csv')
upper_limit = ship_status.Lpp*20
dx          = 10 # [s]
dx_range    = np.arange(0,upper_limit, dx)

ARRAY_INT = np.empty((len(dx_range),1))
ARRAY_INT[:, 0] = dx_range[:]

for file in tqdm.tqdm(files):
    # file = files[0]
    ## input the dsy's data from csv
    TIME_SHERIES_DATA = INPUT_DATA2(file, ship_status.Lpp, ship_status.B, ship_status.X_gps, ship_status.Y_gps)
    if X_axis_SW == 1: # path length
        d = speed_integral(TIME_SHERIES_DATA['SHIP_SPEED_GPS'][:], 60)
    elif X_axis_SW == 2: # distance
        d = distance(TIME_SHERIES_DATA['MS_NORTH_LATITUDE_DECIMAL'][:], TIME_SHERIES_DATA['MS_EAST_LONGITUDE_DECIMAL'][:])

    if d[0] >= ship_status.Lpp*20:
        speed_INT = INTERPOLATE(d, TIME_SHERIES_DATA['SHIP_SPEED_GPS'][:], dx_range, dx)
        # knot → mps
        # speed_INT[:] = kts2mps(speed_INT[:])
        ARRAY_INT = np.block([ARRAY_INT, speed_INT])

### calculate the speed_INT's average and SD
average, SD = SPEED_AVE_SD(ARRAY_INT)
### plot the speed diminishing guideline

### Dividing distance by Lpp 2023/09/12
# ARRAY_INT[:,0] = ARRAY_INT[:,0] / ship_status.Lpp

if timeline_SW == 0:
    fig = plt.figure(figsize=(4*1.414, 4), dpi=300, linewidth=0, edgecolor='w')
    ax1 = fig.add_subplot(111)

    ## plot distance - shipspeed
    # ax1.plot(TIME_SHERIES_DATA['DISTANCE'][:], TIME_SHERIES_DATA['SHIP_SPEED_GPS'][:], ls = '-', lw = 1.0, c = color, alpha = 0.7)

    for i in range(ARRAY_INT.shape[1]-1):
        ax1.plot(ARRAY_INT[:,0], ARRAY_INT[:, i+1], ls = '--', lw = 0.5, c = 'gray', alpha = 0.5, zorder = 0)

    # for i in range(ARRAY_INT2.shape[1]-1):
    #     for j in range(len(ARRAY_INT2[:,0])):
    #         if ARRAY_INT2[j, i+1] == 0 and not j == 0:
    #             limit = j
    #             break
    #     ax1.plot(ARRAY_INT2[:limit,0], ARRAY_INT2[:limit, i+1], ls = '--', lw = 0.8, c = 'b', alpha = 0.7)

    # print(str(ARRAY_INT.shape[1]
    # +ARRAY_INT2.shape[1]
    # ))
    # ax1.scatter(ARRAY_INT[:,0], ARRAY_INT[:, i+1], lw = 0.1, c = 'b', alpha = 0.5)

    ax1.plot(ARRAY_INT[:,0], average,     ls = '--', lw = 1.5, color = '#4DC4FF', zorder = 1, label = r'$\bar{U}$')
    ax1.plot(ARRAY_INT[:,0], average + SD,ls = '--', lw = 1.5, color = '#F6AA00', zorder = 1, label = r'$\bar{U} + \sigma_{U}$')

    ax1.hlines(1.5, xmin = 0, xmax = ship_status.Lpp*20, color = '#03AF7A', ls = '--', lw = 2.0, zorder = 2)
    ax1.text(ship_status.Lpp*20, 1.5, 'minimum speed for steering(=' + r'$1.5\,$' + '[kts])    ', 
             va = 'bottom', ha = 'right'
             )

    # ax1.plot(ARRAY_INT[:,0], average - SD, ls = '-', lw = 2, c = 'y')
    # ax1.plot(ARRAY_INT[:,0],           SD, ls = '-', lw = 2, c = 'm')
    # print(str(average[-1]))
    # print(str(average[-1]+SD[-1]))
    # print(str(average[-1]-SD[-1]))

    ### plot d.slow(R=0)
    df_Dslow = pd.read_csv(LEGACY_DIR + '/real_traj/output_traj_scaled_Dslow.csv')
    # tmp = len(df_Dslow) - 1
    # for i in range(len(df_Dslow)):
    #     if df_Dslow[' u'][i] <= 0:
    #         tmp = i
    #         break
    # df_Dslow = df_Dslow[:tmp]

    ### ax1.plot(df_Dslow[' X'][len(df_Dslow) - 1]-df_Dslow[' X'][:], df_Dslow[' u'][:]*3600/1852, ls = '-', lw = 2, c = 'k')

    ## plot Inoue guideline

    # Kt = [0.0, 1.63, 2.70  , 4.09  , 6.03   , 8.15   , 10.52  , 10.94 ]
    # D  = [0.0, 78.9, 221.66, 501.01, 1002.02, 1506.07, 1997.98, 2083.0]
    ### ax1.plot(D[:], Kt[:], ls = '--', lw = 2, c = 'b')

    # check the initial condition for simulation
    # initialdistance = 883.39811738
    # ax1.plot(initialdistance, 4.9 * 1852/3600, '.', markersize=20, color = 'b')

    ax1.set_xlim(0, 20 * ship_status.Lpp)
    ax1.set_xticks(np.arange(0, 21*ship_status.Lpp, 4*ship_status.Lpp))
    xlabellist = []
    for i in range(0,21,4):
        xlabellist.append(str(i))
    ax1.set_xticklabels(xlabellist)
    ymax = 12 #* 1852/3600
    ax1.set_ylim(0, ymax)
    if X_axis_SW == 1:
        xlabel = 'Path length[m]'
    elif X_axis_SW == 2:
        xlabel = r'$D/L_{\mathrm{pp}}$' #'Distance[m]' \,\mathrm{[m]
    ax1.set_xlabel(xlabel)
    ax1.set_ylabel(r'$U\,\mathrm{[kts]}$')

    # ax1.set_title(target_port.name[1:])

    ## plot regression formula
    # c1 = 0.15
    # c2 = 0
    # ax1.plot(ARRAY_INT[:,0], c1 * ARRAY_INT[:,0]**(1/2)+ c2 * ARRAY_INT[:,0]**2,ls = '-', c = 'm', lw = 2.5)

    ## plot the power approximation fitting curve of U average
    ave_fit, ave_popt = exp_fit(ARRAY_INT[:,0], average)
    ax1.plot(ARRAY_INT[:,0], ave_fit, ls = '-', c = '#005AFF', lw = 2.0, zorder = 2, label = r'$\hat{\bar{U}}$')

    ## plot the power approximation fitting curve of U SD
    SD_fit, SD_popt = exp_fit(ARRAY_INT[:,0], SD)
    # ax1.plot(ARRAY_INT[:,0], SD_fit, ls = '--', c = 'g', lw = 2.5)

    ## plot the power approximation fitting curve of U ave + K*SD
    K = 1 # y = ave + k * SD
    ave_SD_fit, l_popt = exp_fit(ARRAY_INT[:,0], average + K * SD)
    ax1.plot(ARRAY_INT[:,0], ave_fit + K * SD_fit, ls = '-', c = '#FF4B00', lw = 2.0, zorder = 2, label = r'$\hat{\bar{U}}+\hat{\sigma}_U$')

    # # show each coefficient of fittings
    # ax1.text(0, ymax,
    # '\n   ' + r'$\bar{U}$'  + '[mps] = ' + r'$b_{ave.} \cdot x^{a_{ave.}}$' +
    # '\n   ' + r'$a_{ave.}$' + '[mps] = ' + str(ave_popt[0]) +
    # '\n   ' + r'$b_{ave.}$' + '[mps] = ' + str(ave_popt[1]) +
    # '\n   ' + r'$\sigma$'   + '[mps] = ' + r'$b_{SD} \cdot x^{a_{SD}}$' +
    # '\n   ' + r'$a_{SD}$'   + '[mps] = ' + str(SD_popt[0]) +
    # '\n   ' + r'$b_{SD}$'   + '[mps] = ' + str(SD_popt[1]),
    # ha = 'left', va = 'top', color = 'k')

    # guideline_border = np.empty(len(ARRAY_INT[:,0]))
    # for i in range(len(guideline_border)):
    #     guideline_border[i] = max(ave_fit[i] + K * SD_fit[i], 1.5)

    # ax1.fill_between(
    #     ARRAY_INT[:,0], guideline_border, ymax,
    #     facecolor='#FFF100', alpha=0.5, zorder = -1)

    print('a_ave = ' + str(ave_popt[0]))
    print('b_ave = ' + str(ave_popt[1]))
    print('a_SD  = ' + str(SD_popt[0]))
    print('b_SD  = ' + str(SD_popt[1]))

    ### Check the guideline match rate
    if match_SW == 0:
        def guideline(d, k):
            v = max(ave_popt[1] *d ** ave_popt[0] + k * (SD_popt[1] * d ** SD_popt[0]), 1.5 * 1852 / 3600)
            return v
        match_count = np.zeros(len(ARRAY_INT), dtype = 'int')
        match_rate  = np.zeros(len(ARRAY_INT))
        for i in range(len(match_count)):
            for j in range(ARRAY_INT.shape[1]-1):
                if ARRAY_INT[i,j+1] <= guideline(ARRAY_INT[i,0], 1):
                    match_count[i] += 1
            match_rate[i] = match_count[i] / (ARRAY_INT.shape[1]-1)

        ax2 = ax1.twinx()
        ax2.plot(ARRAY_INT[:,0],match_rate,color="lightblue",zorder = 1, lw = 5)
        # ax1.set_zorder(2)
        ax2.set_ylim(0,1)

    # print((ave_popt[1] * initialdistance**(ave_popt[0])) + (SD_popt[1] * initialdistance**(SD_popt[0])))

    ax1.legend(loc = 'upper left')

    plt.tight_layout()
    plt.grid(which='major',color='gray',linestyle='--',linewidth = 0.4,alpha = 0.5)
    # plt.grid(which='minor',color='k',linestyle='--',linewidth = 0.3,alpha = 0.5)

    if X_axis_SW == 1:
        type = '_PATH'
    elif X_axis_SW == 2:
        type = '_DIST'
    fig.savefig(OUT_DIR + '/' + 'GL'+ target_port.name + type + '_debug_20230912.png', pad_inches=0.05, bbox_inches="tight")
    plt.close()

elif pdf_SW == 0:
    fig = plt.figure(figsize=(16, 9), dpi=100, linewidth=0, edgecolor='w')
    ax1 = fig.add_subplot(111)

    # 10x12 の一様乱数を生成
    np.random.seed(0)
    uniform_data = np.random.rand(10, 12)

    d_max   = ship_status.Lpp * 20
    d_range = 50
    d_tmp   = np.arange(0, d_max + d_range, d_range)
    U_max   = 11 #[kn]
    U_range = 0.5
    U_tmp   = np.arange(0, U_max + U_range, U_range)

    array_tmp = np.zeros((len(U_tmp), len(d_tmp)), dtype = int)

    for i in range(ARRAY_INT.shape[0]):
        for j in range(ARRAY_INT.shape[1]-1):
            # print('d = ' + str(ARRAY_INT[i,0]) + ', U = ' + str(ARRAY_INT[i,j+1]))
            for di in range(len(d_tmp)):
                if (d_tmp[di] - d_range/2) <= ARRAY_INT[i,0] < (d_tmp[di] + d_range/2):
                    target_d = di
            for Ui in range(len(U_tmp)):
                if (U_tmp[Ui] - U_range/2) <= ARRAY_INT[i,j] <(U_tmp[Ui] + U_range/2):
                    target_U = Ui
            array_tmp[target_U, target_d] += 1

    array_tmp_ratio = np.zeros((len(U_tmp), len(d_tmp)), dtype = float)
    array_tmp_ratio[:,:] = array_tmp[:,:] / (len(files)*(d_range / dx))
    print(len(files)*(d_range / dx))
    df = pd.DataFrame(data = array_tmp_ratio, columns = d_tmp, index = U_tmp)
    df = df.iloc[::-1]

    # print(df)
    # print(len(files))

    # ヒートマップを出力
    sns.heatmap(df, cmap = 'binary', vmin = 0, vmax = 1,
    # lw = 0.02, linecolor = 'white', 
    # annot = True
    )
    if X_axis_SW == 1:
        xlabel = 'Path length[m]'
    elif X_axis_SW == 2:
        xlabel = 'Distance[m]'
    ax1.set_xlabel(xlabel)
    ax1.set_ylabel('ship speed U[knot]')

    ax1.set_title(target_port.name[1:])


    plt.tight_layout()
    plt.grid(which='major',color='k',linestyle='--',linewidth = 0.4,alpha = 0.5)
    plt.grid(which='minor',color='k',linestyle='--',linewidth = 0.3,alpha = 0.5)

    if X_axis_SW == 1:
        type = '_PATH'
    elif X_axis_SW == 2:
        type = '_DIST'
    fig.savefig(OUT_DIR + '/' + 'SNS'+ target_port.name + type + '.png', pad_inches=0.05, bbox_inches="tight")
    plt.close()

# ガイドラインの近似曲線をcsv出力
CP_array = np.empty((1, 4))
CP_array[0,0] = ave_popt[0]
CP_array[0,1] = ave_popt[1]
CP_array[0,2] = SD_popt[0]
CP_array[0,3] = SD_popt[1]
df_CP = pd.DataFrame(data = CP_array, columns=['a_ave', 'b_ave', 'a_SD', 'b_SD'])
savedir = POST_DIR + '/CheckPoint'
os.makedirs(savedir, exist_ok = True)
df_CP.to_csv(savedir + '/GuidelineFit_debug' + '.csv', index = None)