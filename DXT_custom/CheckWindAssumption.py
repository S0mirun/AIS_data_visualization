### 風外乱を時間的・空間的に一様とする仮定の妥当性を検証する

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
import japanize_matplotlib
import matplotlib.cm as cm
import matplotlib.patches as patches
import seaborn as sns
from scipy import interpolate
from scipy.stats import norm
import scipy

from statistics import stdev, variance, median

plt.rcParams['font.family']       = 'Times New Roman'
plt.rcParams['xtick.direction']   = 'in'
plt.rcParams['ytick.direction']   = 'in'
plt.rcParams['xtick.major.width'] = 1.0
plt.rcParams['ytick.major.width'] = 1.0
plt.rcParams['mathtext.fontset']  = 'stix'
plt.rcParams['font.size']         = 15
plt.rcParams['axes.linewidth']    = 1.0
plt.rcParams["legend.framealpha"] = 1.0



from input_data import INPUT_DATA2
from config import ship_status
from analysis_utils import Angle_mean_variance

dirname = CSV_DIR + '/'
files = glob.glob(dirname + 'target/*' + '.csv')

WIND_D_AVE = np.empty(len(files)) #[rad]
WIND_D_SD  = np.empty(len(files)) #[rad]
WIND_V_AVE = np.empty(len(files))
WIND_V_SD  = np.empty(len(files))

wind_v_list = []
wind_d_list = []

for i in tqdm.tqdm(range(len(files))):
    # file = files[0]
    ## input the dsy's data from csv
    TIME_SHERIES_DATA = INPUT_DATA2(files[i], ship_status.Lpp, ship_status.B, ship_status.X_gps, ship_status.Y_gps)


    # wind_d_tmp = np.empty(len(TIME_SHERIES_DATA['MS_NORTH_LATITUDE_DECIMAL']))
    # tmp_x      = np.empty(len(TIME_SHERIES_DATA['MS_NORTH_LATITUDE_DECIMAL']))
    # tmp_y      = np.empty(len(TIME_SHERIES_DATA['MS_NORTH_LATITUDE_DECIMAL']))
    # for i in range(len(wind_d_tmp)):
    #     wind_d_tmp[i] = np.rad2deg(
    #         np.arctan2(np.sin(np.deg2rad(TIME_SHERIES_DATA['WIND_DIRECTION_DEG'][i])),
    #                    np.cos(np.deg2rad(TIME_SHERIES_DATA['WIND_DIRECTION_DEG'][i])))
    #                    )

    # classify the trajectories by the wind direction
    # for i in range(len(tmp_x)):
    #     tmp_x[i] = np.cos(np.deg2rad(wind_d_tmp[i]))
    #     tmp_y[i] = np.sin(np.deg2rad(wind_d_tmp[i]))
    # tmp_x_ave = np.mean(tmp_x)
    # tmp_y_ave = np.mean(tmp_y)

    # wind_d_ave = np.rad2deg(np.arctan2(tmp_y_ave, tmp_x_ave))
    WIND_V_AVE[i] = np.mean(TIME_SHERIES_DATA['WIND_VELOCITY_MPS'][:])
    WIND_V_SD[i]  = stdev(TIME_SHERIES_DATA['WIND_VELOCITY_MPS'][:])

    WIND_D_AVE[i], wind_d_var = Angle_mean_variance(np.deg2rad(TIME_SHERIES_DATA['WIND_DIRECTION_DEG']))
    WIND_D_SD[i] = (-2 * np.log(1 - wind_d_var)) ** (1/2)

    for j in range(len(TIME_SHERIES_DATA['WIND_VELOCITY_MPS'])):
        wind_v_list.append(TIME_SHERIES_DATA['WIND_VELOCITY_MPS'][j] - WIND_V_AVE[i])
        angle = (np.deg2rad(TIME_SHERIES_DATA['WIND_DIRECTION_DEG'][j]) - WIND_D_AVE[i] + np.pi) % (np.pi * 2) - np.pi
        if angle < -np.pi:
            angle + np.pi * 2
        wind_d_list.append(angle) #rad

### グラフ作成　航跡ごとの平均と標準偏差
fig = plt.figure(figsize=(16, 6), dpi=100, linewidth=0, edgecolor='w')
ax1 = fig.add_subplot(111)

ax1.bar(np.arange(len(files)),  WIND_V_AVE, width = 1.0, yerr = WIND_V_SD, capsize = 3, align="center", edgecolor = 'k', lw = 0.5)

ax1.set_xlim(-0.5, len(files)-0.5)

plt.tight_layout()

fig.savefig(POST_DIR + '/' + 'test_all_1' +  '.png', pad_inches=0.05)
plt.close()


fig = plt.figure(figsize=(16, 6), dpi=100, linewidth=0, edgecolor='w')
ax1 = fig.add_subplot(111)

ax1.bar(np.arange(len(files)),  np.rad2deg(WIND_D_AVE), width = 1.0, yerr = np.rad2deg(WIND_D_SD), capsize = 3, align="center", edgecolor = 'k', lw = 0.5, color = 'tomato')

ax1.set_xlim(-0.5, len(files)-0.5)
ax1.set_ylim(-200, 250)
plt.tight_layout()

fig.savefig(POST_DIR + '/' + 'test_all_2' +  '.png', pad_inches=0.05)
plt.close()


###グラフ作成　横軸が平均風速，縦軸が標準偏差
fig = plt.figure(figsize=(6, 6), dpi=100, linewidth=0, edgecolor='w')
ax1 = fig.add_subplot(111)

ax1.scatter(WIND_V_AVE, WIND_V_SD)

v_list = np.arange(0, np.ceil(np.amax(WIND_V_AVE)), 0.1)
ax1.plot(v_list, v_list ** (1/2)/3, ls = '--', color = 'k')

ax1.set_xlim(0.0, np.ceil(np.amax(WIND_V_AVE)))
ax1.set_ylim(0.0, abs(np.amax(WIND_V_SD))* 1.1)

ax1.set_xlabel(r'$\bar{V}\,\rm{[m/s]}$')
ax1.set_ylabel(r'$\sigma_{V}\,\rm{[m/s]}$')

ax1.text(1.25, 0.1, r'$\sigma_{V}=\sqrt{\bar{V}}/3$', va = 'bottom', ha = 'left')



plt.tight_layout()

fig.savefig(POST_DIR + '/' + 'test_all_3' +  '.png', pad_inches=0.05)
plt.close()

fig = plt.figure(figsize=(6, 6), dpi=100, linewidth=0, edgecolor='w')
ax1 = fig.add_subplot(111)

ax1.scatter(WIND_V_AVE, np.rad2deg(WIND_D_SD), color = 'tomato')
ax1.plot(v_list[1:], 32 * v_list[1:] ** (-3/4), ls = '--', color = 'k')



ax1.set_xlim(0.0, np.ceil(np.amax(WIND_V_AVE)))
ax1.set_ylim(0.0, abs(np.amax(np.rad2deg(WIND_D_SD)))* 1.1)

ax1.set_xlabel(r'$\bar{V}\,\rm{[m/s]}$')
ax1.set_ylabel(r'$\sigma_{\theta}\,\rm{[deg]}$')

ax1.text(1.25, 3, r'$\sigma_{\theta}=32\bar{V}^{-3/4}$', va = 'bottom', ha = 'left')


plt.tight_layout()

fig.savefig(POST_DIR + '/' + 'test_all_4' +  '.png', pad_inches=0.05)
plt.close()


# ###グラフ作成　PDF
fig = plt.figure(figsize=(6, 6), dpi=100, linewidth=0, edgecolor='w')
ax = fig.add_subplot(111)

ax.hist(wind_v_list, bins = 100, density=True, label='data')

mean , std = np.mean(wind_v_list), stdev(wind_v_list)
xmin, xmax = plt.xlim()
ymin, ymax = plt.ylim()
x_axis = np.linspace(xmin, xmax, 100)
pdf = norm.pdf(x_axis, mean, std)
ax.plot(x_axis, pdf)


# 歪度
skew = scipy.stats.skew(wind_v_list)
# 尖度
kurtosis = scipy.stats.kurtosis(wind_v_list)

ax.text(xmin, ymax,
        '\n' + 
        ' skewness: ' + str(np.round(skew,3)) + '\n' + 
        ' kurtosis:   ' + str(np.round(kurtosis,3)),
        va = 'top', ha = 'left')


ax.set_xlim(xmin, xmax)
ax.set_ylim(ymin, ymax)
ax.set_xlabel('distance from mean (wind_v [m/s])')
ax.set_ylabel('density')

plt.tight_layout()


fig.savefig(POST_DIR + '/' + 'test_all_v_hist' +  '.png', pad_inches=0.05)
plt.close()


fig = plt.figure(figsize=(6, 6), dpi=100, linewidth=0, edgecolor='w')
ax = fig.add_subplot(111)

# wind_d_list_debug = []
# for i in range(len(wind_d_list)):
#     if abs(wind_d_list[i]) <= np.pi/2:
#         wind_d_list_debug.append(wind_d_list[i])
# wind_d_list = wind_d_list_debug

mean, var = Angle_mean_variance(wind_d_list)
std = (-2 * np.log(1 - var)) ** (1/2)



# wind_d_list[:] = np.rad2deg(wind_d_list[:])
ax.hist(wind_d_list, bins = 100, density=True, label='data', color = 'tomato', histtype = 'bar')

xmin, xmax = plt.xlim()
ymin, ymax = plt.ylim()
x_axis = np.linspace(xmin, xmax, 100)
pdf = norm.pdf(x_axis, loc = mean, scale = std)
ax.plot(x_axis, pdf)

for i in range(-4, 0, 1):
    tmp = i * std / 10
    pdf = norm.pdf(x_axis, loc = mean, scale = std+tmp)

    ax.plot(x_axis, pdf, ls = '--', lw = 0.8, color = 'k')

# param = norm.fit(wind_d_list)
# pdf2 = norm.pdf(x_axis, loc = param[0], scale = param[1])
# ax.plot(x_axis, pdf2, color = 'k', ls = '--')

ax.vlines(x = -std, ymin = 0, ymax = 1)
ax.vlines(x = std,  ymin = 0, ymax = 1)

# 歪度
skew = scipy.stats.skew(wind_d_list)
# 尖度
kurtosis = scipy.stats.kurtosis(wind_d_list)

ax.text(-np.pi, ymax,
        '\n' + 
        ' skewness: ' + str(np.round(skew,3)) + '\n' + 
        ' kurtosis:   ' + str(np.round(kurtosis,3)),
        va = 'top', ha = 'left')


ax.set_xlim(-np.pi, np.pi)
ax.set_ylim(ymin, ymax)

ax.set_xticks(np.arange(-np.pi, np.pi + np.pi/2, np.pi/2))
ax.set_xticklabels([r'$-\pi$', r'$-\pi/2$', 0, r'$\pi/2$', r'$\pi$'])

ax.set_xlabel('distance from mean (wind_d [rad])')
ax.set_ylabel('density')

plt.tight_layout()


fig.savefig(POST_DIR + '/' + 'test_all_d_hist2' +  '.png', pad_inches=0.05)
plt.close()


count = 0
for i in range(len(wind_d_list)):
    if abs(wind_d_list[i]) <= std:
        count += 1

print(count / len(wind_d_list))
