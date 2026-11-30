import sys as _sys, os as _os
_sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
from config import ship_status, OUT_DIR, CACHE_DIR, CSV_DIR, COORD_PORT_DIR, SIMSET_DIR, POST_DIR, LEGACY_DIR  # DXT_custom: 出力先・対象船

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from matplotlib import gridspec
from matplotlib.collections import LineCollection
import matplotlib.cm as cm
from pathlib import Path
import matplotlib.patches as patches
import datetime as dt
import datetime

import sys
import os

from input_data import CONVERT_LATLONG_FROM_DM_TO_D, GET_MIDSHIP_LATLONG
from ports import *
from config import ship_status
from analysis_utils import convert_to_xy
from MultiPlot import Traj, RealTraj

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
# plt.rcParams['xtick.top'] = True  #x軸の上部目盛り
# plt.rcParams['ytick.right'] = True  #y軸の右部目盛り
#凡例設定
plt.rcParams["legend.fancybox"] = False  # 丸角OFF
plt.rcParams["legend.framealpha"] = 1  # 透明度の指定、0で塗りつぶしなし
plt.rcParams["legend.edgecolor"] = 'black'  # edgeの色を変更
plt.rcParams["legend.markerscale"] = 5 #markerサイズの倍率

def diff(x, h):
    res = x[1:] - x[:-1]
    return res/(h)

def diff4(x, h):
    res = -x[4:] + 8*x[3:-1] - 8*x[1:-3] + x[:-4]
    return res/(12*h)

target_port = Sakai_bay.port1A

test_real = RealTraj()
test_real.input_csv(CSV_DIR + '/Sakai_port1/20210702_1048_Sakai_port1_beathing.csv', COORD_PORT_DIR + '/' + target_port.name + '.csv')

test_real.diff_psi = diff(test_real.psi, 60)
# test_real.diff4_psi = diff4(test_real.psi, 0.5)

fig = plt.figure(figsize=(4*1.414, 4*1.414), dpi=300, linewidth=0, edgecolor='w')
ax1 = fig.add_subplot(111)

ax1.plot(test_real.time, np.rad2deg(test_real.psi),     color = 'b', label = r'$\psi\,$' + '(gyro)')
# ax1.plot(test_real.time[:-1], np.rad2deg(test_real.diff_psi),     color = 'r', label = 'diff')
ax1.plot(test_real.time[:-1], np.rad2deg(test_real.diff_psi)*100,     color = 'r', label = r'$\dot{\psi}\,\times 10^{2}$')


# ax1.plot(test_real.time[2:-2], np.rad2deg(test_real.diff4_psi),     color = 'y', label = 'diff4')

# ax1.plot(test_real.time, np.rad2deg(test_real.psi_GPS), color = 'r', label = 'COG(GPS)')
# ax1.plot(test_real.time, np.rad2deg(test_real.psi_GPS - test_real.psi), color = 'y', label = 'COG-HDG')

ax1.set_ylim(-90,90)
ax1.set_xlim(min(test_real.time), max(test_real.time))

ax1.set_xlabel('time[s]')
ax1.set_ylabel(r'$\psi\,\rm{[deg.]},$' + r'$\,\dot{\psi}\,\rm{[deg./s]}$')

ax1.set_yticks(np.arange(-90, 100, 45))

ax1.grid()


# ax2 = ax1.twinx()
# # ax2.plot(test_real.time, test_real.u, color = 'k', lw = 1.5, label = 'U')
# ax2.plot(test_real.time[:-1], np.rad2deg(test_real.diff_psi)*60,     color = 'r', label = 'diff')
# ax2.set_ylim(-180,180)


ax1.legend()
plt.tight_layout()


fig.savefig(POST_DIR + '/ElementalManeuvering_test' + '.png', pad_inches=0.05)
plt.close()