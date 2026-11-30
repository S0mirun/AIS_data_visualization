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
import glob

from input_data import CONVERT_LATLONG_FROM_DM_TO_D, GET_MIDSHIP_LATLONG
from ports import *
from config import ship_status
from analysis_utils import convert_to_xy, load_target_ship_shape_parameter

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

### Program to plot the simulated traj., real traj., and generated check points in one figure
def ship_shape_fix(shape, r, x, y, psi):
    x_fix = np.cos(shape[:] + psi) * r[:] + x
    y_fix = np.sin(shape[:] + psi) * r[:] + y
    return x_fix, y_fix
## class setting
class Traj:
    def __init__(self):
        self.L = ship_status.Lpp
        self.B = ship_status.B
        self.color = 'gray'
        self.print_span = 60 #[sec]
    
    def set_params(self, **kwargs):
        if not kwargs.get('color') is None:
            self.color = kwargs['color']
        if not kwargs.get('print_span') is None:
            self.print_span = kwargs['print_span']
        if not kwargs.get('label') is None:
            self.label = kwargs['label']

class RealTraj(Traj):
    def __init__(self):
        super().__init__()
    
    def input_csv(self, filename_traj, filename_berth):
        # check the existance of csv file
        filelist = [filename_berth, filename_traj]
        for file in filelist:
            if os.path.isfile(file) == True:
                pass
            else:
                print(file + ' does not exist.')
                sys.exit()
        df = pd.read_csv(filename_traj
                        , header=None, skiprows=1
                        , names = ['date','time', 'latitude', 'longitude','GPS_psi', 'gyro_psi', 'GPS_u', 'log_u', 'wind_dir', 'wind_v']
                        , encoding='shift-JIS'
                         )
        
            # initialize 
        datetime_first = str(df['date'][0])         + ' ' + str(df['time'][0])
        datetime_last  = str(df['date'][len(df)-1]) + ' ' + str(df['time'][len(df)-1])

        TIME = pd.date_range(
        start = dt.datetime.strptime(datetime_first       , '%Y/%m/%d %H:%M:%S')
        , end = dt.datetime.strptime(datetime_last        , '%Y/%m/%d %H:%M:%S')
        , freq = '1min'
        )
        step_len = len(TIME)
        NORTH_LATITUDE_DECIMAL = np.zeros(step_len)
        EAST_LONGITUDE_DECIMAL = np.zeros(step_len)
        HEAD_ANGLE_GPS         = np.zeros(step_len)
        HEAD_ANGLE_GYRO        = np.zeros(step_len)
        SHIP_SPEED_GPS         = np.zeros(step_len)
        SHIP_SPEED_LOG         = np.zeros(step_len)
        WIND_DIRECTION_DEG     = np.zeros(step_len)
        WIND_VELOCITY_MPS      = np.zeros(step_len)

        # replace string in dataframe to zero
        name = ['GPS_psi', 'gyro_psi', 'GPS_u', 'log_u', 'wind_dir', 'wind_v']
        for name in name:
            df[name] = pd.to_numeric(df[name],errors= 'coerce').fillna(0)
        # check the continuity of the AIS log, and interpolate loss
        # check that AIS not act at 23:59. If not, append the last log to dataframe
        if not df['time'][len(df)-1] == TIME[-1].strftime('%X'):
            df_last = pd.DataFrame(
                data = {
                    'date': [df['date'][len(df)-1]],
                    'time':[TIME[-1].strftime('%X')],
                    'latitude':[df['latitude'][len(df)-1]],
                    'longitude':[df['longitude'][len(df)-1]],
                    'GPS_psi':[df['GPS_psi'][len(df)-1]],
                    'gyro_psi':[df['gyro_psi'][len(df)-1]],
                    'GPS_u':[df['GPS_u'][len(df)-1]],
                    'log_u':[df['log_u'][len(df)-1]],
                    'wind_dir':[0.0],
                    'wind_v':[0.0]
                })
            df = pd.concat([df, df_last], ignore_index = True)
        error_sw = 1 # 0: AIS act, 1: AIS not act, 2: AIS not act from 00:00
        ni  = 0
        nni = 0
        AIS_OFF = []
        for i in range(step_len):
            while True:
                date_i = int(dt.datetime.strptime(str(df['time'][ni]), '%H:%M:%S').strftime('%H%M%S'))
                if date_i % 100 == 0:
                    break
                else:
                    ni += 1
                    nni += 1

            if date_i == int(TIME[i].strftime('%H%M%S')):
                if error_sw == 2:
                    for j in range(i):
                        NORTH_LATITUDE_DECIMAL[j] = CONVERT_LATLONG_FROM_DM_TO_D(df['latitude'][ni])
                        EAST_LONGITUDE_DECIMAL[j] = CONVERT_LATLONG_FROM_DM_TO_D(df['longitude'][ni])
                        HEAD_ANGLE_GPS[j]         = df['GPS_psi'][ni]
                        HEAD_ANGLE_GYRO[j]        = df['gyro_psi'][ni]
                        SHIP_SPEED_GPS[j]         = df['GPS_u'][ni]
                        SHIP_SPEED_LOG[j]         = df['log_u'][ni]
                        WIND_DIRECTION_DEG[j]     = df['wind_dir'][ni]
                        WIND_VELOCITY_MPS[j]      = df['wind_v'][ni]

                NORTH_LATITUDE_DECIMAL[i] = CONVERT_LATLONG_FROM_DM_TO_D(df['latitude'][ni])
                EAST_LONGITUDE_DECIMAL[i] = CONVERT_LATLONG_FROM_DM_TO_D(df['longitude'][ni])
                HEAD_ANGLE_GPS[i]         = df['GPS_psi'][ni]
                HEAD_ANGLE_GYRO[i]        = df['gyro_psi'][ni]
                SHIP_SPEED_GPS[i]         = df['GPS_u'][ni]
                SHIP_SPEED_LOG[i]         = df['log_u'][ni]
                WIND_DIRECTION_DEG[i]     = df['wind_dir'][ni]
                WIND_VELOCITY_MPS[i]      = df['wind_v'][ni]
                error_sw = 0
                ni += 1
            elif i == 0 or error_sw == 2:
                error_sw = 2
            else:
                NORTH_LATITUDE_DECIMAL[i] = NORTH_LATITUDE_DECIMAL[ni-(nni+1)]
                EAST_LONGITUDE_DECIMAL[i] = EAST_LONGITUDE_DECIMAL[ni-(nni+1)]
                HEAD_ANGLE_GPS[i]         = df['GPS_psi'][ni-(nni+1)]
                HEAD_ANGLE_GYRO[i]        = df['gyro_psi'][ni-(nni+1)]
                SHIP_SPEED_GPS[i]         = df['GPS_u'][ni-(nni+1)]
                SHIP_SPEED_LOG[i]         = df['log_u'][ni-(nni+1)]
                WIND_DIRECTION_DEG[i]     = df['wind_dir'][ni-(nni+1)]
                WIND_VELOCITY_MPS[i]      = df['wind_v'][ni-(nni+1)]
                error_sw = 1

            if error_sw == 1 or error_sw == 2: # AIS not act
                AIS_OFF.append(TIME[i])

        OFF_start = []
        OFF_end   = []
        for i in range(len(AIS_OFF)):
            if i == 0:
                OFF_start.append(AIS_OFF[i])
            elif not AIS_OFF[i] == AIS_OFF[i-1] + datetime.timedelta(minutes=1):
                OFF_end.append(AIS_OFF[i-1])
                OFF_start.append(AIS_OFF[i])
        if not len(AIS_OFF) == 0:
            OFF_end.append(AIS_OFF[-1])

        MS_NORTH_LATITUDE_DECIMAL, MS_EAST_LONGITUDE_DECIMAL = GET_MIDSHIP_LATLONG(NORTH_LATITUDE_DECIMAL, EAST_LONGITUDE_DECIMAL, HEAD_ANGLE_GYRO, self.L, self.B, ship_status.X_gps, ship_status.Y_gps)

        # convert latlong to XY
        df_berth = pd.read_csv(filename_berth)
        latlon = np.empty((len(MS_NORTH_LATITUDE_DECIMAL), 2))
        latlon[:, 0] = MS_NORTH_LATITUDE_DECIMAL[:]
        latlon[:, 1] = MS_EAST_LONGITUDE_DECIMAL[:]
        latlon_df = pd.DataFrame(data = latlon, columns= ['latitude', 'longitude'])
        xy = convert_to_xy(latlon_df, df_berth['Latitude'][0], df_berth['Longitude'][0], df_berth['Psi[deg]'][0])
        xy = xy.values

        self.time    = np.empty(len(TIME))
        self.X       = np.empty(len(TIME)); self.u        = np.empty(len(TIME))
        self.Y       = np.empty(len(TIME)); self.vm       = np.empty(len(TIME))
        self.psi     = np.empty(len(TIME)); self.r        = np.empty(len(TIME))
        self.delta_d = np.empty(len(TIME)); self.n_prop_d = np.empty(len(TIME))
        self.delta_r = np.empty(len(TIME)); self.n_prop_r = np.empty(len(TIME))
        self.n_bt    = np.empty(len(TIME)); self.n_st     = np.empty(len(TIME))
        self.windd   = np.empty(len(TIME)); self.windv    = np.empty(len(TIME))

        self.psi_GPS = np.empty(len(TIME))

        for i in range(len(self.time)):
            self.time[i] = 60.0 * i
        self.X[:]     = xy[:,0]; self.u[:] = SHIP_SPEED_GPS[:] * 1852 / 3600
        self.Y[:]     = xy[:,1]
        self.psi[:]   = np.deg2rad(HEAD_ANGLE_GYRO[:] - df_berth['Psi[deg]'][0])
        # self.windd[:] = np.deg2rad(WIND_DIRECTION_DEG[:])- df_berth['Psi[deg]'][0]
        self.windd[:] = np.rad2deg(np.arctan2(np.sin(np.deg2rad(WIND_DIRECTION_DEG[:] - (df_berth['Psi[deg]'][0]))), np.cos(np.deg2rad(WIND_DIRECTION_DEG[i] - (df_berth['Psi[deg]'][0])))))

        self.windv[:] = WIND_VELOCITY_MPS[:]

        self.psi_GPS = np.deg2rad(HEAD_ANGLE_GPS[:] - df_berth['Psi[deg]'][0])

class SimlationTraj(Traj):
    def __init__(self):
        super().__init__()


    def input_csv(self, filename):
        # check the existance of csv file
        filelist = [filename]
        for file in filelist:
            if os.path.isfile(file) == True:
                pass
            else:
                print(file + ' does not exist.')
                sys.exit()
        df = pd.read_csv(filename)
        step_len = len(df['time'])
        self.time     = np.empty(step_len)
        self.X        = np.empty(step_len); self.u  =       np.empty(step_len)
        self.Y        = np.empty(step_len); self.vm =       np.empty(step_len)
        self.psi      = np.empty(step_len); self.r  =       np.empty(step_len)
        self.delta_d  = np.empty(step_len); self.n_prop_d = np.empty(step_len)
        self.delta_r  = np.empty(step_len); self.n_prop_r = np.empty(step_len)
        self.n_bt     = np.empty(step_len); self.n_st     = np.empty(step_len)
        self.windd    = np.empty(step_len); self.windv    = np.empty(step_len)

        self.time[:]    = df['time'][:]
        self.X[:]       = df[' X'][:]                      ; self.u[:]        = df[' u'][:]
        self.Y[:]       = df[' Y'][:]                      ; self.vm[:]       = df[' vm'][:]
        self.psi[:]     = df[' psi'][:]                    ; self.r[:]        = df[' r'][:]
        self.delta_d[:] = df[' delta_rudder(direction)'][:]; self.n_prop_d[:] = df[' n_prop(direction)'][:]
        self.delta_r[:] = df[' delta_rudder(real)'][:]     ; self.n_prop_r[:] = df[' n_prop(real)'][:]
        self.n_bt[:]    = df[' n_bt'][:]                   ; self.n_st[:]     = df[' n_st'][:]
        self.windd[:]   = df[' windd'][:]                  ; self.windv[:]    = df[' windv'][:]

class CheckPoint(Traj):
    def __init__(self):
        super().__init__()

        self.U_min = 2.0 * 1852 / 3600 #[mps]
        self.K     = 1                 # Coefficient of SD

    def input_csv(self, filename):
        # check the existance of csv file
        filelist = [filename]
        for file in filelist:
            if os.path.isfile(file) == True:
                pass
            else:
                print(file + ' does not exist.')
                sys.exit()
        df = pd.read_csv(filename)

        self.X = np.empty(len(df['x[m]'])); self.cc = np.empty(len(df['x[m]']))
        self.A = np.empty(len(df['x[m]'])); self.B  = np.empty(len(df['x[m]']))

        self.X = df['x[m]'][:]; self.cc = df['cc'][:]
        self.A = df['A'][:]   ; self.B  = df['B'][:]

    def input_guideline(self, filename):
        # check the existance of csv file
        filelist = [filename]
        for file in filelist:
            if os.path.isfile(file) == True:
                pass
            else:
                print(file + ' does not exist.')
                sys.exit()
        df = pd.read_csv(filename)

        self.a_ave = df['a_ave']; self.b_ave = df['b_ave']
        self.a_SD = df['a_SD']  ; self.b_SD = df['b_SD']


target_port = Sakai_bay.port1A

test_sim = SimlationTraj()
test_sim.input_csv('Output/CMA-ES/case290/simulation_traj.csv')
test_sim.set_params(color = 'r', label = 'sim')

test_real = RealTraj()
test_real.input_csv(CSV_DIR + '/Sakai_port1/20210702_1048_Sakai_port1_beathing.csv', COORD_PORT_DIR + '/' + target_port.name + '.csv')
test_real.set_params(color = 'b', label = 'real')

test_CP = CheckPoint()
test_CP.input_csv('Output/CheckPoint/GeneratedTraj_0.0[rad].csv')
test_CP.input_guideline('Output/CheckPoint/GuidelineFit.csv')
test_CP.set_params(color = 'c')


traj_list = [
    test_sim,
    test_real,
]
CP_list = [
    test_CP
]

fig = plt.figure(figsize=(12, 8), dpi = 300, constrained_layout=True)

gs = gridspec.GridSpec(4, 3, figure=fig)
ax1 = fig.add_subplot(gs[:, 0:2]) # XY
ax2 = fig.add_subplot(gs[0, 2]) # X
ax3 = fig.add_subplot(gs[1, 2]) # Y
ax4 = fig.add_subplot(gs[2, 2]) # u
ax5 = fig.add_subplot(gs[3, 2]) # psi
# ax6 = fig.add_subplot(gs[4, 2]) # windd

# surrondings plot

df_map_simple = pd.read_csv(LEGACY_DIR + '/mapdata/sakai_csv_files/berth_simplified_xy.csv')
map_X = df_map_simple['x [m]'][:]
map_Y = df_map_simple['y [m]'][:]

ax1.fill_betweenx(
    map_X,
    map_Y,
    facecolor='g',
    alpha=0.3
)
ax1.plot(
    map_Y,
    map_X,
    color = "k",
    linestyle ="--",
    lw = 0.5,
    alpha = 0.8
)

### ship shape plot
ship_shape = load_target_ship_shape_parameter('inputfile/Targetship_fixed.csv', 1)
interval = 60 # sec
for traj in traj_list:
    for i in range(len(traj.time)):
        if traj.time[i] % interval == 0:
            XX,YY = ship_shape_fix(
                ship_shape['THETA'][:],
                ship_shape['R'][:],
                traj.Y[i],
                traj.X[i],
                np.pi/2 - traj.psi[i]
                )
            ax1.plot(XX,YY,color = traj.color,linestyle ="-",lw = 0.8, zorder = 2)
    XX,YY = ship_shape_fix(
        ship_shape['THETA'][:],
        ship_shape['R'][:],
        traj.Y[-1],
        traj.X[-1],
        np.pi/2 - traj.psi[-1]
        )
    ax1.plot(XX,YY,color = traj.color,linestyle ="-",lw = 0.8, zorder = 2)

# Wind annotate plot
AnnotateScale = 30
for i in range(len(test_real.time)):
    theta =   np.pi/2 - np.deg2rad(test_real.windd[i])
    r     =  test_real.windv[i]
    ax1.annotate(
        '',
        xy     = [test_real.Y[i], test_real.X[i]],
        xytext = [test_real.Y[i] + AnnotateScale * r * np.cos(theta), test_real.X[i] + AnnotateScale * r * np.sin(theta)],
        arrowprops=dict(shrink=0, width=2, headwidth=8,
                        headlength=5, connectionstyle='arc3',
                        facecolor='skyblue', edgecolor='skyblue'),
        alpha = 0.4
    )
# Wind annotate legend
AnnotateLegendX = -780
AnnotateLegendY = -30

ax1.annotate(
    '',
    xy     = [AnnotateLegendY+AnnotateScale/2, AnnotateLegendX],
    xytext = [AnnotateLegendY-AnnotateScale/2, AnnotateLegendX],
    arrowprops=dict(shrink=0, width=2, headwidth=8,
                    headlength=5, connectionstyle='arc3',
                    facecolor='skyblue', edgecolor='skyblue'),
    alpha = 1
)
ax1.text(AnnotateLegendY, AnnotateLegendX+20, 'True wind\n1.0[m/s]', va = 'bottom', ha = 'center')


# XY plot
for traj in traj_list:
    ax1.plot(traj.Y, traj.X, color = traj.color, ls = '--', label = traj.label)



# CP plot
ax1.scatter([-28.912919843298535, -21.431753950226557],[-90, -40], color = 'tomato', s = 30, zorder = 3)

ax1.set_xlim(-600, 50)
ax1.set_ylim(-900, 50)
ax1.set_xticks(np.arange(-600, 50+10, 100))
ax1.set_yticks(np.arange(-900, 50+10, 100))
ax1.set_aspect('equal')
ax1.legend()
ax1.grid()
ax1.set_xlabel(r'$Y\,\rm{[m]}$')
ax1.set_ylabel(r'$X\,\rm{[m]}$')

# start plot
ax1.scatter(test_sim.Y[0], test_sim.X[0], color = 'k', s = 30, zorder = 3)
ax1.text(test_sim.Y[0], test_sim.X[0], 'start  ', va = 'bottom', ha = 'right')

# get the timing sim and real are equal
for i in range(len(test_real.time)):
    if abs(test_real.X[i] - test_sim.X[0]) <= 1e-6:
        if abs(test_real.Y[i] - test_sim.Y[0]) <= 1e-6:
            sim_start_i = i
            break

# t_max
t_max = 0
for traj in traj_list:
    if traj.time[-1] > t_max:
        t_max = traj.time[-1] - 60 * sim_start_i

# X plot
ax2.plot(test_sim.time, test_sim.X, color = test_sim.color)
ax2.plot(test_real.time[:-sim_start_i], test_real.X[sim_start_i:], color = test_real.color)
ax2.grid()
ax2.set_xlim(0, t_max)
ax2.set_ylabel(r'$X\,\rm{[m]}$')
ax2.set_yticks(np.arange(-1000, 50+10, 500))
ax2.set_xticklabels([])

# Y plot
ax3.plot(test_sim.time, test_sim.Y, color = test_sim.color)
ax3.plot(test_real.time[:-sim_start_i], test_real.Y[sim_start_i:], color = test_real.color)
ax3.grid()
ax3.set_xlim(0, t_max)
ax3.set_ylabel(r'$Y\,\rm{[m]}$')
ax3.set_yticks(np.arange(-1000, 50+10, 500))
ax3.set_xticklabels([])

# U plot
ax4.plot(test_sim.time, test_sim.u, color = test_sim.color)
ax4.plot(test_real.time[:-sim_start_i], test_real.u[sim_start_i:], color = test_real.color)
ax4.grid()
ax4.set_xlim(0, t_max)
ax4.set_ylabel(r'$U\,\rm{[kts]}$')
ax4.set_yticks(np.arange(0.0, 5.0, 1.0))
ax4.set_xticklabels([])

# psi plot
ax5.plot(test_sim.time, np.rad2deg(test_sim.psi), color = test_sim.color)
ax5.plot(test_real.time[:-sim_start_i], np.rad2deg(test_real.psi[sim_start_i:]), color = test_real.color)
ax5.grid()
ax5.set_xlim(0, t_max)
ax5.set_ylabel(r'$\psi\,\rm{[deg.]}$')
ax5.set_yticks(np.arange(-90, 100, 45))
ax5.set_xlabel('time[s]')

plt.tight_layout()

fig.savefig(POST_DIR + '/MultiPlot.png', pad_inches=0.05)


