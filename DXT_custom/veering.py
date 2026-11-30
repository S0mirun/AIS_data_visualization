import sys as _sys, os as _os
_sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
from terrain import iter_curves, iter_polygons, polygon_path
from matplotlib.collections import PathCollection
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
import matplotlib.patheffects as patheffects
import seaborn as sns
import pickle


plt.rcParams['font.family']       = 'Times New Roman'
plt.rcParams['xtick.direction']   = 'inout'
plt.rcParams['ytick.direction']   = 'inout'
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

from input_data import INPUT_DATA2, READ_LATLONG, GET_BERTHING_DATA, pickle_dump, pickle_load

from ports import *
from config import ship_status
from analysis_utils import convert_to_xy, latlon_parameter, INTERPOLATE, distance, speed_integral, SPEED_AVE_SD, cal_cc, RENEWXYLIM, expand_lim, GETFINAL

### input target files extracted by DXT.py
## Output switch
timeline_SW = 1 # 0:ON, 1:OFF
pdf_SW      = 0 # 0:ON, 1:OFF
mode_SW     = 1 # 0: plot psi, 1: target, 2: get the angle and latlong of berth, 3: plot Y-path length

target_port = Sakai_bay.port1A
# make directory to save figures
savedirroot = OUT_DIR + '/CPalgo'
os.makedirs(savedirroot, exist_ok=True)
savedir = savedirroot + '/' + target_port.name
os.makedirs(savedir, exist_ok=True)

dirname = CSV_DIR + '/'
# files = glob.glob(dirname + '*' + 'beathing' + '*' + '.csv')
files = glob.glob(dirname + target_port.name + '/*' + '.csv')

cm = plt.get_cmap("coolwarm")

### initialize
upper_limit = ship_status.Lpp*20
dx          = 10 # [s]
dx_range    = np.arange(0,upper_limit, dx)
RatioLim    = 1.2

cc = np.empty(len(dx_range))

ARRAY_PSI = np.empty((len(dx_range),1))
PSI_TMP   = np.empty((len(dx_range),1))

ARRAY_PSI[:, 0] = dx_range[:]

ARRAY_INT = np.empty((len(dx_range),1))
ARRAY_INT[:, 0] = dx_range[:]

WF_Y_ARRAY = np.empty(len(files))

if mode_SW == 0:
    for file in tqdm.tqdm(files):
        # file = files[0]
        ## input the dsy's data from csv
        TIME_SHERIES_DATA = INPUT_DATA2(file, ship_status.Lpp, ship_status.B, ship_status.X_gps, ship_status.Y_gps)
        d = speed_integral(TIME_SHERIES_DATA['SHIP_SPEED_GPS'][:], 60)

        PSI_INT   = INTERPOLATE(d, TIME_SHERIES_DATA['HEAD_ANGLE_GYRO'][:], dx_range, dx)
        for i in range(len(PSI_INT)):
            PSI_TMP[i] = -np.rad2deg(np.arctan2(np.sin(np.deg2rad(PSI_INT[i] - PSI_INT[0])), np.cos(np.deg2rad(PSI_INT[i] - PSI_INT[0]))))
        ARRAY_PSI = np.block([ARRAY_PSI, PSI_TMP])



    fig = plt.figure(figsize=(16, 9), dpi=100, linewidth=0, edgecolor='w')
    ax1 = fig.add_subplot(111)


    for i in range(ARRAY_PSI.shape[1]-1):
        ax1.plot(ARRAY_PSI[:,0], ARRAY_PSI[:, i+1], ls = '-.', lw = 0.8, c = 'tomato', alpha = 0.7)

    ax1.set_xlim(0, ship_status.Lpp*20)
    ax1.set_ylim(-180, 180)
    xlabel = 'Path length[m]'
    ax1.set_xlabel(xlabel)
    ax1.set_ylabel(r'$\psi\,\rm{[deg.]}$')

    ax1.set_title(target_port.name[1:])


    plt.tight_layout()
    plt.grid(which='major',color='k',linestyle='--',linewidth = 0.4,alpha = 0.5)
    plt.grid(which='minor',color='k',linestyle='--',linewidth = 0.3,alpha = 0.5)


    fig.savefig(OUT_DIR + '/' + 'PSI_relative'+ target_port.name + '.png', pad_inches=0.05)
    plt.close()

elif mode_SW == 1 or mode_SW == 3:
    df_berth = pd.read_csv(COORD_PORT_DIR + '/' + target_port.name + '.csv')
    # print(df_berth['Latitude'][0])
    if mode_SW == 3:
        print('plot the path length - Y graph')
        fig2 = plt.figure(figsize=(16, 9), dpi=100, linewidth=0, edgecolor='w')
        ax = fig2.add_subplot(111)
        # for file in tqdm.tqdm(files):
        #     # file = files[0]
        #     ## input the dsy's data from csv
        #     TIME_SHERIES_DATA = INPUT_DATA2(file, ship_status.Lpp, ship_status.B, ship_status.X_gps, ship_status.Y_gps)
        #     d = speed_integral(TIME_SHERIES_DATA['SHIP_SPEED_GPS'][:], 60)

    wind_d = np.zeros(len(files))
    wind_v = np.zeros(len(files))
    Y1     = np.zeros(len(files))
    Psi2   = np.zeros(len(files))

    fig = plt.figure(figsize=(5, 5), dpi=300, linewidth=0, edgecolor='w')
    # ax1 = fig.add_subplot(121)
    # ax2 = fig.add_subplot(422)
    # ax3 = fig.add_subplot(424)
    # ax4 = fig.add_subplot(426)
    # ax5 = fig.add_subplot(428)
    ax1 = fig.add_subplot(111)

    # 地図: raw_datas/terrain の陸地ポリゴン（停泊点の周囲 ±0.05°）を停泊点基準の XY 座標に変換し、
    # 陸地を塗りつぶしてから海岸線を描く（図の横軸 = y [m], 縦軸 = x [m]）
    def berth_xy_of(lon, lat):
        berth_latlon_df = pd.DataFrame({'latitude': lat, 'longitude': lon})
        berth_xy = convert_to_xy(berth_latlon_df, df_berth['Latitude'][0], df_berth['Longitude'][0], df_berth['Psi[deg]'][0]).values
        return berth_xy[:, 1], berth_xy[:, 0]

    terrain_range = (df_berth['Latitude'][0] - 0.05, df_berth['Latitude'][0] + 0.05,
                     df_berth['Longitude'][0] - 0.05, df_berth['Longitude'][0] + 0.05)
    land_paths = [polygon_path([berth_xy_of(lon, lat) for lon, lat in rings]) for rings in iter_polygons(*terrain_range)]
    if land_paths:
        ax1.add_collection(PathCollection(land_paths, facecolors = 'lightgray', edgecolors = 'none', zorder = 0))
    for berth_EAST_LONGITUDE, berth_NORTH_LATITUDE in iter_curves(*terrain_range):
        ax1.plot(
            *berth_xy_of(berth_EAST_LONGITUDE, berth_NORTH_LATITUDE),
            color = "k",
            linestyle ="-",
            lw = 0.5
        )
    # set the initial max/min value to draw traj. in figure
    xmin = ymin = - ship_status.Lpp / 2
    xmax = ymax =   ship_status.Lpp / 2
    # set tmin to renew the max/min value to draw traj. in figure
    tlim = 30
    # set xmin/xmax and ymin/ymax of figure of Y-pathlength
    xmin2 = 0
    xmax2 = 1000
    ymax2 = ymin2 = 0
    for file_i in tqdm.tqdm(range(len(files))):
        file_id = Path(files[file_i]).stem
        file_id = file_id.split('_')[0] + file_id.split('_')[1]
        # print(file_id)
        date_id = datetime.datetime.strptime(file_id, '%Y%m%d%H%M')
        # print(date_id)
    ## input the dsy's data from csv
        TIME_SHERIES_DATA = INPUT_DATA2(files[file_i], ship_status.Lpp, ship_status.B, ship_status.X_gps, ship_status.Y_gps)
        for i in range(len(TIME_SHERIES_DATA['TIME'][:])):
            if date_id == TIME_SHERIES_DATA['TIME'][i]:
                # print(TIME_SHERIES_DATA['TIME'][i])
                t0_i = i
                break
        TIME_RELATIVE = np.zeros(len(TIME_SHERIES_DATA['TIME']), dtype = 'int')
        for i in range(len(TIME_RELATIVE)):
            TIME_RELATIVE[i] = i - t0_i
        latlon = np.empty((len(TIME_SHERIES_DATA['MS_NORTH_LATITUDE_DECIMAL']), 2))
        latlon[:, 0] = TIME_SHERIES_DATA['MS_NORTH_LATITUDE_DECIMAL'][:]
        latlon[:, 1] = TIME_SHERIES_DATA['MS_EAST_LONGITUDE_DECIMAL'][:]
        latlon_df = pd.DataFrame(data = latlon, columns= ['latitude', 'longitude'])
        # print(latlon_df)
        xy = convert_to_xy(latlon_df, df_berth['Latitude'][0], df_berth['Longitude'][0], df_berth['Psi[deg]'][0]) # In the future, going to bring the origin latlon from df_rest_all rest point
        # print(xy)
        xy = xy.values
        
        # get the max/min value to draw traj. in figure
        xmin, xmax, ymin, ymax = RENEWXYLIM(TIME_RELATIVE, xy, xmin, xmax, ymin, ymax, tlim)


        # ## calculate t1
        # for i in range(len(xy)):
        #     if abs(xy[i,0]) <= ship_status.Lpp /10: # sgn change?
        #         t1 = TIME_SHERIES_DATA['TIME'][i]
        #         i1 = i
        #         break

        ## calculate the distance of positions between that of each time and that of the rest points
        d_distance = np.empty(len(TIME_SHERIES_DATA['MS_NORTH_LATITUDE_DECIMAL']))
        for i in range(len(d_distance)):
            d_distance[i] = ((xy[-1,0] - xy[i,0])**2 + (xy[-1,1] - xy[i,1])**2)**(1/2)
        
        d_pathlength = speed_integral(TIME_SHERIES_DATA['SHIP_SPEED_GPS'][:], 60)

        ## calculate psi relative of each time to thatbof the rest points
        psi_relative = np.empty(len(TIME_SHERIES_DATA['MS_NORTH_LATITUDE_DECIMAL']))
        for i in range(len(psi_relative)):
            psi_relative[i] = np.rad2deg(np.arctan2(np.sin(np.deg2rad(TIME_SHERIES_DATA['HEAD_ANGLE_GYRO'][i] - TIME_SHERIES_DATA['HEAD_ANGLE_GYRO'][-1])), np.cos(np.deg2rad(TIME_SHERIES_DATA['HEAD_ANGLE_GYRO'][i] - TIME_SHERIES_DATA['HEAD_ANGLE_GYRO'][-1]))))


        ## calcukate the psi rate
        GET_BERTHING_DATA(TIME_SHERIES_DATA, xy[:,0], xy[:,1], 0, len(TIME_SHERIES_DATA['TIME'][:]))

        ## wind average
        wind_d_tmp = np.empty(len(TIME_SHERIES_DATA['MS_NORTH_LATITUDE_DECIMAL']))
        tmp_x      = np.empty(len(TIME_SHERIES_DATA['MS_NORTH_LATITUDE_DECIMAL']))
        tmp_y      = np.empty(len(TIME_SHERIES_DATA['MS_NORTH_LATITUDE_DECIMAL']))
        for i in range(len(wind_d_tmp)):
            wind_d_tmp[i] = np.rad2deg(np.arctan2(np.sin(np.deg2rad(TIME_SHERIES_DATA['WIND_DIRECTION_DEG'][i] - TIME_SHERIES_DATA['HEAD_ANGLE_GYRO'][-1])), np.cos(np.deg2rad(TIME_SHERIES_DATA['WIND_DIRECTION_DEG'][i] - TIME_SHERIES_DATA['HEAD_ANGLE_GYRO'][-1]))))

        # classify the trajectories by the wind direction
        for i in range(len(tmp_x)):
            tmp_x[i] = np.cos(np.deg2rad(wind_d_tmp[i]))
            tmp_y[i] = np.sin(np.deg2rad(wind_d_tmp[i]))
        tmp_x_ave = np.mean(tmp_x)
        tmp_y_ave = np.mean(tmp_y)
        wind_d_ave = np.rad2deg(np.arctan2(tmp_y_ave, tmp_x_ave))

        wind_v_ave = np.mean(TIME_SHERIES_DATA['WIND_VELOCITY_MPS'][:])
        # calculate the Y component of average wind
        WF_Y = wind_v_ave * tmp_y_ave
        WF_Y_ARRAY[file_i] = WF_Y
        # fitting the range of force to that of colormap 
        limit = 5
        if abs(WF_Y) >= limit:
            color_id_WF_Y = np.sign(WF_Y) * limit
            print('limitter active')
            print(WF_Y)
        else:
            color_id_WF_Y = WF_Y
        color_id_WF_Y = color_id_WF_Y * (0.5/limit) + 0.5
        traj_color = np.array([cm(color_id_WF_Y)])

        Y_INT = INTERPOLATE(d_pathlength, xy[:,1], dx_range, dx)
        ARRAY_INT = np.block([ARRAY_INT, Y_INT])

        ## plot 
        ax1.plot(xy[:, 1], xy[:, 0], ls = '--', lw = 1.0, 
                 color = 'gray' ,#traj_color, 
                 alpha = 0.8, zorder = 1)
        # ax1.plot(xy[0,1], xy[0,0], '.', color = 'r', zorder = 2)
        # plt.grid(which='major',color='k',linestyle='--',linewidth = 0.4,alpha = 0.5)
        # plt.grid(which='minor',color='k',linestyle='--',linewidth = 0.3,alpha = 0.5)

        # ax2.plot(TIME_RELATIVE, xy[:,0], ls = '--', lw = 1.0, c = traj_color, alpha = 1.0)

        # # ax2.vlines(x = i1, ymin = np.amin(xy[:,0]), ymax = np.amax(xy[:,0]))
        # # plt.grid(which='major',color='k',linestyle='--',linewidth = 0.4,alpha = 0.5)
        # # plt.grid(which='minor',color='k',linestyle='--',linewidth = 0.3,alpha = 0.5)


        # ax3.plot(TIME_RELATIVE, xy[:,1], ls = '--', lw = 1.0, c = traj_color, alpha = 1.0)

        # # ax3.vlines(x = t1, ymin = np.amin(xy[:,1]), ymax = np.amax(xy[:,1]))
        # # ax3.hlines(y = xy[i1,1],  xmin = TIME_SHERIES_DATA['TIME'][0], xmax = TIME_SHERIES_DATA['TIME'][-1], lw = 1.0, ls = '--')
        # # ax3.text(TIME_SHERIES_DATA['TIME'][0], xy[i1,1], str(xy[i1,1]), ha = 'left', va = 'top')

        # # plt.grid(which='major',color='k',linestyle='--',linewidth = 0.4,alpha = 0.5)
        # # plt.grid(which='minor',color='k',linestyle='--',linewidth = 0.3,alpha = 0.5)




        # # ax4.plot(TIME_RELATIVE, d[:], ls = '-', lw = 1.5, c = 'tomato', alpha = 1.0)
        # # ax4.set_xlim(TIME_SHERIES_DATA['TIME'][0], TIME_SHERIES_DATA['TIME'][-1])
        # # ax4.set_ylim(0, np.amax(d[:]))
        # # ax4.set_ylabel('distance[m]')

        # ax4.plot(TIME_RELATIVE, psi_relative[:], ls = '--', lw = 1.0, c = traj_color, alpha = 1.0)
        # # degmax = max(abs(np.amax(psi_relative[:])), abs(np.amin(psi_relative[:])))
        # # ax4.vlines(x = t1, ymin = -degmax, ymax = degmax)
        # # ax4.hlines(y = 0,  xmin = TIME_SHERIES_DATA['TIME'][0], xmax = TIME_SHERIES_DATA['TIME'][-1], lw = 0.5, ls = '--')
        # # ax4.hlines(y = psi_relative[i1],  xmin = TIME_SHERIES_DATA['TIME'][0], xmax = TIME_SHERIES_DATA['TIME'][-1], lw = 1.0, ls = '--')
        # # ax4.text(TIME_SHERIES_DATA['TIME'][0], psi_relative[i1], str(psi_relative[i1]), ha = 'left', va = 'top')

        # ax5.plot(TIME_RELATIVE, np.rad2deg(TIME_SHERIES_DATA['r']), ls = '--', lw = 1.0, c = traj_color, alpha = 1.0)

        if mode_SW == 3:
            ax.plot(xy[:,0],      xy[:,1], ls = '--', lw = 1.0, c = traj_color, alpha = 1.0)
            # ax.plot(d_pathlength, xy[:,1], ls = '--', lw = 1.0, c = traj_color, alpha = 1.0)
            # ax.scatter(dx_range, Y_INT, c = traj_color)
            ax.set_ylabel(r'$Y\,\rm{[m]}$')
            # ax.set_xlabel('path length[m]')
            ax.set_xlabel(r'$X\,\rm{[m]}$')
            plt.tight_layout()

            # get ymin/ymax of figure of Y-pathlength
            for j in range(len(dx_range)):
                if dx_range[j] == xmax2:
                    ymin2 = min(np.amin(Y_INT[:j]), ymin2)
                    ymax2 = max(np.amax(Y_INT[:j]), ymax2)
                    break
        # ax4.set_ylim(-degmax, degmax)

        wind_d[file_i] = wind_d_ave
        wind_v[file_i] = wind_v_ave
        Y1[file_i]     = xy[t0_i,1]
        Psi2[file_i]   = psi_relative[t0_i]


    # ax1.hlines(y =  ship_status.Lpp /10,  xmin = -3000, xmax = 3000, lw = 1.0, ls = '--')
    # ax1.hlines(y = -ship_status.Lpp /10,  xmin = -3000, xmax = 3000, lw = 1.0, ls = '--')

    # ax1.vlines(0,ymin = -3000, ymax = 3000, color = 'k', lw = 1.0, zorder = 1)
    # ax1.hlines(0,xmin = -3000, xmax = 3000, color = 'k', lw = 1.0, zorder = 1)
    # ax1.plot(0,0, '.', color = 'k')
    ax1.xaxis.tick_top()
    ax1.yaxis.tick_right()


    ax1.spines["left"].set_color("none")      # グラフ右側の軸(枠)を消す
    ax1.spines["bottom"].set_color("none")        # グラフ上側の軸(枠)を消す
    ax1.spines['right'].set_position('zero')    #グラフ左側の軸(枠)が原点を通る
    ax1.spines['top'].set_position('zero') 

    ax1.set_xlabel(r'$Y\,\rm{[m]}$')
    ax1.set_ylabel(r'$X\,\rm{[m]}$')

    ax1.set_xticks(np.arange(-800,xmax+1,200))
    labels = ax1.set_xticklabels( [ ( x if x!=0 else '') for x in np.arange(-800,xmax+1,200)] )
    # for t in labels :
    #     t.set_path_effects([patheffects.Stroke(linewidth=3,foreground='white'),patheffects.Normal()])

    ax1.set_yticks(np.arange(-1000,ymax + 1,200))
    labels = ax1.set_yticklabels( [ ( y if y!=0 else '') for y in np.arange(-1000,ymax + 1,200)] )
    # for t in labels :
    #     t.set_path_effects([patheffects.Stroke(linewidth=3,foreground='white'),patheffects.Normal()])

    ax1.tick_params(which='major',direction='inout',length=5)


    ax1.axis('scaled')

    # ax1.set_ylim(np.amin(xy[:,0]), np.amax(xy[:,0]) + ship_status.Lpp /5)
    # ax1.set_xlim(np.amin(xy[:,1]), np.amax(xy[:,1]) + ship_status.Lpp /5)
    ymin, ymax = expand_lim(ymin, ymax, RatioLim)
    ax1.set_ylim(-1000, ymax)
    xmin, xmax = expand_lim(xmin, xmax, RatioLim)
    ax1.set_xlim(-800, xmax)


    # ax2.set_ylabel(r'$X\,\rm{[m]}$')
    # ax2.set_xlim(TIME_SHERIES_DATA['TIME'][0], TIME_SHERIES_DATA['TIME'][-1])
    # ax2.set_ylim(np.amin(xy[:,0]), np.amax(xy[:,0]))

    # ax3.set_ylabel(r'$Y\,\rm{[m]}$')
    # ax3.set_xlim(TIME_SHERIES_DATA['TIME'][0], TIME_SHERIES_DATA['TIME'][-1])
    if mode_SW == 3:
        ymin2, ymax2 = expand_lim(ymin2, ymax2, RatioLim)
        # ax.set_ylim(ymin2, ymax2)
        # ax.set_xlim(xmin2, xmax2)
        ax.grid(which='major',color='k',linestyle='--',linewidth = 0.4,alpha = 0.5)
        ax.grid(which='minor',color='k',linestyle='--',linewidth = 0.3,alpha = 0.5)

        ## cal the correlation coefficient between the path length and Y [m]
        for j in tqdm.tqdm(range(len(dx_range))):
            # print(ARRAY_INT[j, 1:])
            cc[j] = cal_cc(WF_Y_ARRAY, ARRAY_INT[j, 1:], str(int(dx_range[j])) + '[m]', savedir)
        fig_cc = plt.figure(figsize=(16, 9), dpi=100, linewidth=0, edgecolor='w')
        ax_cc = fig_cc.add_subplot(111)
        ax_cc.plot(dx_range, cc)
        ax_cc.scatter(dx_range, cc)
        cc_max = np.amax(cc)
        for j in range(len(cc)):
            if cc[j] == cc_max:
                cc_max_d = j
                break
        ax_cc.vlines(x = dx_range[cc_max_d], ymin = -1, ymax = 1, lw = 0.8, ls = '--')
        ax_cc.hlines(y = cc_max, xmin = xmin2, xmax = xmax2, lw = 0.8, ls = '--')
        ax_cc.text(dx_range[cc_max_d], cc_max, str(int(dx_range[cc_max_d])) + '[m], ' + str(cc_max), ha = 'left', va = 'bottom')

        ax_cc.set_xlim(xmin2,xmax2)
        ax_cc.set_ylim(-1,1)
        ax_cc.set_xlabel(r'$X\,\rm{[m]}$')
        ax_cc.set_ylabel('correlation coefficient')
        plt.tight_layout()
        fig_cc.savefig(savedir + '/' + 'cc_overview.png', pad_inches=0.05)

    # ax3.set_ylim(np.amin(xy[:,1]), np.amax(xy[:,1]))
    # ax4.set_ylabel(r'$\psi\,\rm{[deg.]}$')
    # ax5.set_ylabel(r'$r\,\rm{[deg./s]}$')

    plt.tight_layout()

    # plt.grid(which='major',color='k',linestyle='--',linewidth = 0.4,alpha = 0.5)
    # plt.grid(which='minor',color='k',linestyle='--',linewidth = 0.3,alpha = 0.5)

    fig.savefig(savedir + '/' + 'traj' + target_port.name + '2.png', pad_inches=0.05)

    if mode_SW == 3:
        fig2.savefig(savedir + '/' + 'XY'+ target_port.name + '.png', pad_inches=0.05)
        plt.close()
    plt.close()

elif mode_SW == 2:
    print('mode 2: get the angle and latlong of the berth from df_rest_all')
    df_rest_all  = pickle_load(CACHE_DIR + '/df_rest_all.pickle')
    GETFINAL(df_rest_all, files, COORD_PORT_DIR + '/' + target_port.name + '.csv')


        





