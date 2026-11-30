### DXT.py の出力（csv, 航跡図, 全体図, 動画）
# 元: Program/Output.py のうちデータ切り取り結果の出力に関係する関数のみ
# 地図は raw_datas/terrain の海岸線（terrain.plot_terrain）で描画する
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from matplotlib import gridspec
from matplotlib.collections import LineCollection
import matplotlib.cm as cm
import matplotlib.patches as patches

import os

import datetime
import glob
import math
import cv2
import tqdm

from input_data import CONVERT_LATLONG_FROM_D_TO_DM, INPUT_DATA
from terrain import plot_terrain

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

# function to change the color of one graph in continuous
def single_line_stacks(x, y):
    """Parameters
    x: numpy 1D array
    y: numpy 1D array
    x and y should be the same size.
    """
    lines = []
    for coord in range(1, len(x), 2):
        # 1つのグラフを3点に分割して
        # その配列同士を被らせるようにstackする
        x_elems = x[coord-1:coord+2]
        y_elems = y[coord-1:coord+2]
        lines.append(np.column_stack([x_elems, y_elems]))
    return lines

def ship_shape_fix(shape, r, x, y, psi):
    x_fix = np.cos(shape[:] + psi) * r[:] + x
    y_fix = np.sin(shape[:] + psi) * r[:] + y
    return x_fix, y_fix

def OUTPUT_MOVIE(TIME_SHERIES_DATA, ship_shape, img_outdir, print_interval, print_FPS, file, case_ID, t_start, t_end):

    filenum = 0
    fig = plt.figure(figsize=(16.3, 10), dpi=100, linewidth=0, edgecolor='w')

    ax1 = fig.add_subplot(121)
    ax2 = fig.add_subplot(522)
    ax3 = fig.add_subplot(524)
    ax4 = fig.add_subplot(526)
    ax5 = fig.add_subplot(528)
    ax6 = fig.add_subplot(5,2,10)
    ax7 = ax6.twinx()

    # min and max value setting
    minX_time = min(TIME_SHERIES_DATA['TIME'])
    maxX_time = max(TIME_SHERIES_DATA['TIME'])

    minY_lat = min(TIME_SHERIES_DATA['NORTH_LATITUDE_DECIMAL']) - 2
    maxY_lat = max(TIME_SHERIES_DATA['NORTH_LATITUDE_DECIMAL']) + 2
    minY_long = min(TIME_SHERIES_DATA['EAST_LONGITUDE_DECIMAL']) - 2
    maxY_long = max(TIME_SHERIES_DATA['EAST_LONGITUDE_DECIMAL']) + 2
    minY_psi = 0   # [deg]
    maxY_psi = 360 # [deg]
    minY_U = min(min(TIME_SHERIES_DATA['SHIP_SPEED_GPS']), min(TIME_SHERIES_DATA['SHIP_SPEED_LOG']))
    maxY_U = max(max(TIME_SHERIES_DATA['SHIP_SPEED_GPS']), max(TIME_SHERIES_DATA['SHIP_SPEED_LOG']))
    minY_windd = 0   # [deg]
    maxY_windd = 360 # [deg]
    minY_windv = 0
    maxY_windv = np.ceil(max(TIME_SHERIES_DATA['WIND_VELOCITY_MPS']))
    if not maxY_windv % 2 == 0:
         maxY_windv += 1

    for i in tqdm.tqdm(range(len(TIME_SHERIES_DATA['TIME'][t_start:t_end])), leave = False):
        if i % print_interval == 0:
            i += t_start
            # reset fig
            ax1.clear()
            ax2.clear()
            ax3.clear()
            ax4.clear()
            ax5.clear()
            ax6.clear()
            ax7.clear()

            # plot surroundings（表示範囲 ±0.005° より少し広く海岸線を取得）
            plot_terrain(
                ax1,
                TIME_SHERIES_DATA['MS_NORTH_LATITUDE_DECIMAL'][i] - 0.02,
                TIME_SHERIES_DATA['MS_NORTH_LATITUDE_DECIMAL'][i] + 0.02,
                TIME_SHERIES_DATA['MS_EAST_LONGITUDE_DECIMAL'][i] - 0.02,
                TIME_SHERIES_DATA['MS_EAST_LONGITUDE_DECIMAL'][i] + 0.02,
                color = "k", lw = 0.8
            )

            ### plot traj
            if i == len(TIME_SHERIES_DATA['TIME']):
                traj_i = i
            else:
                traj_i = i + 1
            ax1.plot(
                TIME_SHERIES_DATA['EAST_LONGITUDE_DECIMAL'][:traj_i],
                TIME_SHERIES_DATA['NORTH_LATITUDE_DECIMAL'][:traj_i],
                color = "y",
                linestyle ="--",
                lw = 0.5,
                alpha = 0.5
            )
            ax1.plot(
                TIME_SHERIES_DATA['MS_EAST_LONGITUDE_DECIMAL'][:traj_i],
                TIME_SHERIES_DATA['MS_NORTH_LATITUDE_DECIMAL'][:traj_i],
                color = "gray",
                linestyle ="--",
                lw = 0.8
            )
            ax1.plot(
                TIME_SHERIES_DATA['EAST_LONGITUDE_DECIMAL'][i],
                TIME_SHERIES_DATA['NORTH_LATITUDE_DECIMAL'][i],
                color = "y",
                marker = '.',
                markersize = 5.0,
                alpha = 0.5
            )
            ax1.plot(
                TIME_SHERIES_DATA['MS_EAST_LONGITUDE_DECIMAL'][i],
                TIME_SHERIES_DATA['MS_NORTH_LATITUDE_DECIMAL'][i],
                color = "gray",
                marker = '.',
                markersize = 10.0
            )


            ## ship shape plot by gyro HDG
            XX,YY = ship_shape_fix(
                ship_shape['THETA'][:], 
                ship_shape['R'][:], 
                TIME_SHERIES_DATA['MS_EAST_LONGITUDE_DECIMAL'][i], 
                TIME_SHERIES_DATA['MS_NORTH_LATITUDE_DECIMAL'][i], 
                np.deg2rad(90 - TIME_SHERIES_DATA['HEAD_ANGLE_GYRO'][i])
                )
            ax1.plot(XX,YY,color = "b",linestyle ="-",lw = 0.8)

            ## plot direction vector by GPS
            # get the r and theta of vector
            theta = np.deg2rad(90 - TIME_SHERIES_DATA['HEAD_ANGLE_GPS'][i])
            r     = TIME_SHERIES_DATA['SHIP_SPEED_GPS'][i]
            ax1.annotate(
                '',
                xy     = [TIME_SHERIES_DATA['MS_EAST_LONGITUDE_DECIMAL'][i]+ 0.0001 * (1852 / 3600) *  r * np.cos(theta), TIME_SHERIES_DATA['MS_NORTH_LATITUDE_DECIMAL'][i] + 0.0001 * (1852 / 3600) * r * np.sin(theta)],
                xytext = [TIME_SHERIES_DATA['MS_EAST_LONGITUDE_DECIMAL'][i], TIME_SHERIES_DATA['MS_NORTH_LATITUDE_DECIMAL'][i]],
                arrowprops=dict(shrink=0, width=0.5, headwidth=4, 
                                headlength=10, connectionstyle='arc3',
                                facecolor='r', edgecolor='r')
            )

            ## plot TRUE wind vector 
            theta =  np.deg2rad(90 - TIME_SHERIES_DATA['WIND_DIRECTION_DEG'][i])
            r     =  TIME_SHERIES_DATA['WIND_VELOCITY_MPS'][i]
            ax1.annotate(
                '',
                xy     = [TIME_SHERIES_DATA['MS_EAST_LONGITUDE_DECIMAL'][i], TIME_SHERIES_DATA['MS_NORTH_LATITUDE_DECIMAL'][i]],
                xytext = [TIME_SHERIES_DATA['MS_EAST_LONGITUDE_DECIMAL'][i] + 0.0001 * r * np.cos(theta), TIME_SHERIES_DATA['MS_NORTH_LATITUDE_DECIMAL'][i] + 0.0001 * r * np.sin(theta)],
                arrowprops=dict(shrink=0, width=2, headwidth=8, 
                                headlength=5, connectionstyle='arc3',
                                facecolor='skyblue', edgecolor='skyblue'),
                alpha = 0.4

            )
            ax1.axis('scaled')
            # ax1.set_aspect('equal')

           ## set x-y plot axis limit
            latmin  = TIME_SHERIES_DATA['MS_EAST_LONGITUDE_DECIMAL'][i] - 0.005
            latmax  = TIME_SHERIES_DATA['MS_EAST_LONGITUDE_DECIMAL'][i] + 0.005
            longmin = TIME_SHERIES_DATA['MS_NORTH_LATITUDE_DECIMAL'][i] - 0.005
            longmax = TIME_SHERIES_DATA['MS_NORTH_LATITUDE_DECIMAL'][i] + 0.005

            ax1.set_xlim(latmin, latmax)  
            ax1.set_ylim(longmin, longmax)
            plt.grid(which='major',color='k',linestyle='--',linewidth = 1.0,alpha = 0.5)
            plt.grid(which='minor',color='k',linestyle='--',linewidth = 0.3,alpha = 0.5)

            ax1.xaxis.set_tick_params(rotation=90)
            ax1.yaxis.set_tick_params(rotation=0)
            ax1.set_xticks([])
            ax1.set_yticks([])
            ## show grid
            lat_range = np.arange(math.floor(latmin * 10 ** 2)/(10 ** 2), math.ceil(latmax * 10 ** 2) / (10 ** 2), 0.002)
            long_range = np.arange(math.floor(longmin * 10 ** 2)/(10 ** 2), math.ceil(longmax * 10 ** 2) / (10 ** 2), 0.002)
            for j in range(len(lat_range)):
                for k in range(len(long_range)):
                    ax1.plot(lat_range[j],long_range[k],marker = "+", markersize = 8, color = 'b', alpha = 0.3)
            ## show now latlong
            ax1.hlines(TIME_SHERIES_DATA['MS_NORTH_LATITUDE_DECIMAL'][i], latmin, TIME_SHERIES_DATA['MS_EAST_LONGITUDE_DECIMAL'][i], color = "k", linestyle = ":", lw = 0.5)
            ax1.vlines(TIME_SHERIES_DATA['MS_EAST_LONGITUDE_DECIMAL'][i], longmin, TIME_SHERIES_DATA['MS_NORTH_LATITUDE_DECIMAL'][i], color = "k", linestyle = ":", lw = 0.5)
            ax1.text(
                latmin,
                TIME_SHERIES_DATA['MS_NORTH_LATITUDE_DECIMAL'][i],
                 ' ' + str(np.round(TIME_SHERIES_DATA['MS_NORTH_LATITUDE_DECIMAL'][i],5)) + '°N ',
                ha = 'left',
                va = 'bottom'
            )
            ax1.text(
                TIME_SHERIES_DATA['MS_EAST_LONGITUDE_DECIMAL'][i],
                longmin,
                 ' ' + str(np.round(TIME_SHERIES_DATA['MS_EAST_LONGITUDE_DECIMAL'][i],5)) + '°E ',
                ha = 'right',
                va = 'bottom'
            )

            ## show text
            ax1.text(
                latmax,
                longmax,
                '\n' + 
                'COG(GPS, deg)  = ' + str(TIME_SHERIES_DATA['HEAD_ANGLE_GPS'][i]) + ' \n' + 
                'HDG(GYRO, deg) = ' + str(TIME_SHERIES_DATA['HEAD_ANGLE_GYRO'][i]) + ' \n' + 
                'SPD(GPS, knot)  = ' + str(TIME_SHERIES_DATA['SHIP_SPEED_GPS'][i]) + ' \n' + 
                'SPD(LOG, knot)  = ' + str(TIME_SHERIES_DATA['SHIP_SPEED_LOG'][i]) + ' \n' +
                'wind direction(deg)   = ' + str(TIME_SHERIES_DATA['WIND_DIRECTION_DEG'][i]) + ' \n' + 
                'wind velocity(mps)    = ' + str(TIME_SHERIES_DATA['WIND_VELOCITY_MPS'][i]) + ' \n' +  # 修正: 元は GPS船速 を表示していた
                'grid spacing     = ' + '0.002' + "° ",
                ha = 'right',
                va = 'top'
            )
            ax1.text(
                latmax,
                longmin,
                str(TIME_SHERIES_DATA['TIME'][i]) + ' ',
                ha = 'right',
                va = 'bottom'
            )
            OFF_sw = 0
            for j in range(len(TIME_SHERIES_DATA['AIS_OFF'])):
                if TIME_SHERIES_DATA['TIME'][i] == TIME_SHERIES_DATA['AIS_OFF'][j]:
                    ax1.text(
                        latmin,
                        longmax,
                        '\n AIS disable',
                        ha = 'left',
                        va = 'top',
                        color = 'r', 
                        fontsize = 20.0
                    )
                    break

            # ax1.annotate(
            #     '', 
            #     xy=[TIME_SHERIES_DATA['EAST_LONGITUDE_DECIMAL'][i] + 0.004, TIME_SHERIES_DATA['NORTH_LATITUDE_DECIMAL'][i] - 0.002],
            #     xytext=[TIME_SHERIES_DATA['EAST_LONGITUDE_DECIMAL'][i] + 0.002, TIME_SHERIES_DATA['NORTH_LATITUDE_DECIMAL'][i] - 0.002],
            #     arrowprops=dict(arrowstyle= "|-|")
            # )

            plt.tight_layout()


            ### lat-long plot
            ## lat
            # ax2.plot(
            #     TIME_SHERIES_DATA['TIME'][:],
            #     TIME_SHERIES_DATA['NORTH_LATITUDE_DECIMAL'][:],
            #     color = "r",
            #     lw = 0.8
            # )
            ax2.plot(
                TIME_SHERIES_DATA['TIME'][t_start:t_end],
                TIME_SHERIES_DATA['MS_NORTH_LATITUDE_DECIMAL'][t_start:t_end],
                color = "r",
                lw = 0.8
            )
            for j in range(len(TIME_SHERIES_DATA['AIS_OFF_START'])):
                ax2.axvspan(TIME_SHERIES_DATA['AIS_OFF_START'][j], TIME_SHERIES_DATA['AIS_OFF_END'][j], color = "coral", alpha = 0.5)

            ax2.set_xlim(TIME_SHERIES_DATA['TIME'][t_start], TIME_SHERIES_DATA['TIME'][t_end-1])
            dist = abs(np.amax(TIME_SHERIES_DATA['MS_NORTH_LATITUDE_DECIMAL'][t_start:t_end]) - np.amin(TIME_SHERIES_DATA['MS_NORTH_LATITUDE_DECIMAL'][t_start:t_end]))
            ax2.set_ylim(
                np.amin(TIME_SHERIES_DATA['MS_NORTH_LATITUDE_DECIMAL'][t_start:t_end]) - dist * 0.1,
                np.amax(TIME_SHERIES_DATA['MS_NORTH_LATITUDE_DECIMAL'][t_start:t_end]) + dist * 0.1
                )
            # ax2.set_xticks(np.arange(TIME_SHERIES_DATA['TIME'][t_start], TIME_SHERIES_DATA['TIME'][t_end]
            # , datetime.timedelta(hours = 2)
            # ))
            # ax2.set_xticklabels(['00', '02', '04', '06', '08', '10', '12', '14', '16', '18', '20', '22']) # going to format

            # ax2.text(
            #     minX_time,
            #     minY_lat,
            #     ' ' + str(np.round(TIME_SHERIES_DATA['NORTH_LATITUDE_DECIMAL'][i],5)),
            #     ha = 'left',
            #     va = 'bottom',
            #     size = 30,
            #     alpha = 0.2
            # )
            ax2.vlines(
                TIME_SHERIES_DATA['TIME'][i],
                minY_lat,
                maxY_lat,
                color = 'y',
                lw = 0.8,
                linestyle = ':'
            )
            ax2.plot(
                TIME_SHERIES_DATA['TIME'][i],
                TIME_SHERIES_DATA['MS_NORTH_LATITUDE_DECIMAL'][i],
                color = 'y',
                markersize = 10.0,
                marker = '.'
            )
            ax2.set_ylabel('Lat[deg]')
            ax2.set_axisbelow(True)
            ax2.grid(which='major',color='k',linestyle='--',linewidth = 0.4,alpha = 0.5)
            ax2.grid(which='minor',color='k',linestyle='--',linewidth = 0.3,alpha = 0.5)
            plt.tight_layout()

            ## long
            # ax3.plot(
            #     TIME_SHERIES_DATA['TIME'][:],
            #     TIME_SHERIES_DATA['EAST_LONGITUDE_DECIMAL'][:],
            #     color = "r",
            #     lw = 0.8
            # )
            ax3.plot(
                TIME_SHERIES_DATA['TIME'][t_start:t_end],
                TIME_SHERIES_DATA['MS_EAST_LONGITUDE_DECIMAL'][t_start:t_end],
                color = "r",
                lw = 0.8
            )

            ax3.set_xlim(TIME_SHERIES_DATA['TIME'][t_start], TIME_SHERIES_DATA['TIME'][t_end-1])
            dist = abs(np.amax(TIME_SHERIES_DATA['MS_EAST_LONGITUDE_DECIMAL'][t_start:t_end]) - np.amin(TIME_SHERIES_DATA['MS_EAST_LONGITUDE_DECIMAL'][t_start:t_end]))
            ax3.set_ylim(
                np.amin(TIME_SHERIES_DATA['MS_EAST_LONGITUDE_DECIMAL'][t_start:t_end]) - dist * 0.1,
                np.amax(TIME_SHERIES_DATA['MS_EAST_LONGITUDE_DECIMAL'][t_start:t_end]) + dist * 0.1
                )
            # ax3.set_xticks(np.arange(TIME_SHERIES_DATA['TIME'][0], TIME_SHERIES_DATA['TIME'][-1], datetime.timedelta(hours = 2)))
            # ax3.set_xticklabels(['00', '02', '04', '06', '08', '10', '12', '14', '16', '18', '20', '22']) # going to format
            ax3.vlines(
                TIME_SHERIES_DATA['TIME'][i],
                minY_long,
                maxY_long,
                color = 'y',
                lw = 0.8,
                linestyle = ':'
            )
            ax3.plot(
                TIME_SHERIES_DATA['TIME'][i],
                TIME_SHERIES_DATA['MS_EAST_LONGITUDE_DECIMAL'][i],
                color = 'y',
                markersize = 10.0,
                marker = '.'
            )
            for j in range(len(TIME_SHERIES_DATA['AIS_OFF_START'])):
                ax3.axvspan(TIME_SHERIES_DATA['AIS_OFF_START'][j], TIME_SHERIES_DATA['AIS_OFF_END'][j], color = "coral", alpha = 0.5)
            ax3.set_ylabel('Long[deg]')
            ax3.set_axisbelow(True)
            ax3.grid(which='major',color='k',linestyle='--',linewidth = 0.4,alpha = 0.5)
            ax3.grid(which='minor',color='k',linestyle='--',linewidth = 0.3,alpha = 0.5)
            plt.tight_layout()


            ### head angle plot
            # ax4.plot(
            #     TIME_SHERIES_DATA['TIME'][t_start:t_end],
            #     TIME_SHERIES_DATA['HEAD_ANGLE_GPS'][t_start:t_end],
            #     color = "r",
            #     lw = 0.8,
            #     label = 'GPS'
            # )
            ax4.plot(
                TIME_SHERIES_DATA['TIME'][t_start:t_end],
                TIME_SHERIES_DATA['HEAD_ANGLE_GYRO'][t_start:t_end],
                color = "b",
                lw = 0.8,
                label = 'gyro'
            )
            for j in range(len(TIME_SHERIES_DATA['AIS_OFF_START'])):
                ax4.axvspan(TIME_SHERIES_DATA['AIS_OFF_START'][j], TIME_SHERIES_DATA['AIS_OFF_END'][j], color = "coral", alpha = 0.5)

            ax4.set_xlim(TIME_SHERIES_DATA['TIME'][t_start], TIME_SHERIES_DATA['TIME'][t_end-1])

            # dist = max(
            #     abs(np.amax(TIME_SHERIES_DATA['HEAD_ANGLE_GPS'][t_start:t_end]) - np.amin(TIME_SHERIES_DATA['HEAD_ANGLE_GPS'][t_start:t_end])),
            #     abs(np.amax(TIME_SHERIES_DATA['HEAD_ANGLE_GYRO'][t_start:t_end]) - np.amin(TIME_SHERIES_DATA['HEAD_ANGLE_GYRO'][t_start:t_end]))
            # )
            # ax4.set_ylim(
            #     min(np.amin(TIME_SHERIES_DATA['HEAD_ANGLE_GPS'][t_start:t_end]), np.amin(TIME_SHERIES_DATA['HEAD_ANGLE_GYRO'][t_start:t_end])) - dist * 0.1,
            #     max(np.amax(TIME_SHERIES_DATA['HEAD_ANGLE_GPS'][t_start:t_end]), np.amax(TIME_SHERIES_DATA['HEAD_ANGLE_GYRO'][t_start:t_end])) + dist * 0.1
            #     )
            # ax4.set_xticks(np.arange(TIME_SHERIES_DATA['TIME'][0], TIME_SHERIES_DATA['TIME'][-1], datetime.timedelta(hours = 2)))
            ax4.set_ylim(0, 360)
            ax4.set_yticks([0,180, 360])
            # ax4.set_xticklabels(['00', '02', '04', '06', '08', '10', '12', '14', '16', '18', '20', '22']) # going to format
            ax4.vlines(
                TIME_SHERIES_DATA['TIME'][i],
                minY_psi,
                maxY_psi,
                color = 'y',
                lw = 0.8,
                linestyle = ':'
            )
            ax4.plot(
                TIME_SHERIES_DATA['TIME'][i],
                TIME_SHERIES_DATA['HEAD_ANGLE_GYRO'][i],
                color = 'y',
                markersize = 10.0,
                marker = '.'
            )
            # ax4.plot(
            #     TIME_SHERIES_DATA['TIME'][i],
            #     TIME_SHERIES_DATA['HEAD_ANGLE_GPS'][i],
            #     color = 'y',
            #     markersize = 10.0,
            #     marker = '.'
            # )
            ax4.set_ylabel('HDG[deg]')
            ax4.set_axisbelow(True)
            ax4.grid(which='major',color='k',linestyle='--',linewidth = 0.4,alpha = 0.5)
            ax4.grid(which='minor',color='k',linestyle='--',linewidth = 0.3,alpha = 0.5)
            ax4.legend(ncol = 2, loc = 'upper left', framealpha = 0.7)
            plt.tight_layout()

            ### ship speed plot
            ax5.plot(
                TIME_SHERIES_DATA['TIME'][t_start:t_end],
                TIME_SHERIES_DATA['SHIP_SPEED_GPS'][t_start:t_end],
                color = "r",
                lw = 0.8,
                label = 'GPS'
            )
            ax5.plot(
                TIME_SHERIES_DATA['TIME'][t_start:t_end],
                TIME_SHERIES_DATA['SHIP_SPEED_LOG'][t_start:t_end],
                color = "b",
                lw = 0.8,
                label = 'log'
            )
            for j in range(len(TIME_SHERIES_DATA['AIS_OFF_START'])):
                ax5.axvspan(TIME_SHERIES_DATA['AIS_OFF_START'][j], TIME_SHERIES_DATA['AIS_OFF_END'][j], color = "coral", alpha = 0.5)

            ax5.set_xlim(TIME_SHERIES_DATA['TIME'][t_start], TIME_SHERIES_DATA['TIME'][t_end-1])
            dist = max(
                abs(np.amax(TIME_SHERIES_DATA['SHIP_SPEED_GPS'][t_start:t_end]) - np.amin(TIME_SHERIES_DATA['SHIP_SPEED_GPS'][t_start:t_end])),
                abs(np.amax(TIME_SHERIES_DATA['SHIP_SPEED_LOG'][t_start:t_end]) - np.amin(TIME_SHERIES_DATA['SHIP_SPEED_LOG'][t_start:t_end]))
            )
            ax5.set_ylim(
                min(np.amin(TIME_SHERIES_DATA['SHIP_SPEED_GPS'][t_start:t_end]), np.amin(TIME_SHERIES_DATA['SHIP_SPEED_LOG'][t_start:t_end])) - dist * 0.1,
                max(np.amax(TIME_SHERIES_DATA['SHIP_SPEED_GPS'][t_start:t_end]), np.amax(TIME_SHERIES_DATA['SHIP_SPEED_LOG'][t_start:t_end])) + dist * 0.1
                )
            # ax5.set_xticks(np.arange(TIME_SHERIES_DATA['TIME'][0], TIME_SHERIES_DATA['TIME'][-1], datetime.timedelta(hours = 2)))
            # ax5.set_xticklabels(['00', '02', '04', '06', '08', '10', '12', '14', '16', '18', '20', '22']) # going to format
            ax5.vlines(
                TIME_SHERIES_DATA['TIME'][i],
                minY_U,
                maxY_U,
                color = 'y',
                lw = 0.8,
                linestyle = ':'
            )
            ax5.plot(
                TIME_SHERIES_DATA['TIME'][i],
                TIME_SHERIES_DATA['SHIP_SPEED_GPS'][i],
                color = 'y',
                markersize = 10.0,
                marker = '.'
            )
            ax5.plot(
                TIME_SHERIES_DATA['TIME'][i],
                TIME_SHERIES_DATA['SHIP_SPEED_LOG'][i],
                color = 'y',
                markersize = 10.0,
                marker = '.'
            )
            ax5.set_ylabel('SPD[knot]')
            ax5.set_axisbelow(True)
            ax5.grid(which='major',color='k',linestyle='--',linewidth = 0.4,alpha = 0.5)
            ax5.grid(which='minor',color='k',linestyle='--',linewidth = 0.3,alpha = 0.5)
            ax5.legend(ncol = 2, loc = 'upper left', framealpha = 0.7)
            plt.tight_layout()

            ### wind plot
            ax6.plot(
                TIME_SHERIES_DATA['TIME'][:],
                TIME_SHERIES_DATA['WIND_DIRECTION_DEG'][:],
                color = "r",
                lw = 0.8,
                label = 'direction[deg]'
            )
            ax7.plot(
                TIME_SHERIES_DATA['TIME'][:],
                TIME_SHERIES_DATA['WIND_VELOCITY_MPS'][:],
                color = "b",
                lw = 0.8,
                label = 'velocity[mps]'
            )
            ax6.set_xlim(minX_time, maxX_time)
            ax6.set_ylim(minY_windd, maxY_windd)
            ax7.set_ylim(minY_windv, maxY_windv)
            ax6.set_xlim(TIME_SHERIES_DATA['TIME'][t_start], TIME_SHERIES_DATA['TIME'][t_end-1])
            dist = abs(np.amax(TIME_SHERIES_DATA['WIND_DIRECTION_DEG'][t_start:t_end]) - np.amin(TIME_SHERIES_DATA['WIND_DIRECTION_DEG'][t_start:t_end]))
            ax6.set_ylim(
                np.amin(TIME_SHERIES_DATA['WIND_DIRECTION_DEG'][t_start:t_end]) - dist * 0.1,
                np.amax(TIME_SHERIES_DATA['WIND_DIRECTION_DEG'][t_start:t_end]) + dist * 0.1
                )
            dist = abs(np.amax(TIME_SHERIES_DATA['WIND_VELOCITY_MPS'][t_start:t_end]) - np.amin(TIME_SHERIES_DATA['WIND_VELOCITY_MPS'][t_start:t_end]))
            ax7.set_ylim(
                np.amin(TIME_SHERIES_DATA['WIND_VELOCITY_MPS'][t_start:t_end]) - dist * 0.1,
                np.amax(TIME_SHERIES_DATA['WIND_VELOCITY_MPS'][t_start:t_end]) + dist * 0.1
                )
            ax6.vlines(
                TIME_SHERIES_DATA['TIME'][i],
                minY_windd,
                maxY_windd,
                color = 'y',
                lw = 0.8,
                linestyle = ':'
            )
            ax6.plot(
                TIME_SHERIES_DATA['TIME'][i],
                TIME_SHERIES_DATA['WIND_DIRECTION_DEG'][i],
                color = 'y',
                markersize = 10.0,
                marker = '.'
            )
            ax7.plot(
                TIME_SHERIES_DATA['TIME'][i],
                TIME_SHERIES_DATA['WIND_VELOCITY_MPS'][i],
                color = 'y',
                markersize = 10.0,
                marker = '.'
            )
            for j in range(len(TIME_SHERIES_DATA['AIS_OFF_START'])):
                ax6.axvspan(TIME_SHERIES_DATA['AIS_OFF_START'][j], TIME_SHERIES_DATA['AIS_OFF_END'][j], color = "coral", alpha = 0.5)
            ax6.set_ylabel('Wind')
            ax6.set_xlabel('time')
            # ax7.set_xticks(np.arange(TIME_SHERIES_DATA['TIME'][0], TIME_SHERIES_DATA['TIME'][-1], datetime.timedelta(hours = 2)))
            # ax7.set_xticklabels(['00', '02', '04', '06', '08', '10', '12', '14', '16', '18', '20', '22']) # going to format
            ax6.set_yticks([0,180,360])
            ax7.set_yticks([minY_windv, maxY_windv/2, maxY_windv])
            ax6.set_axisbelow(True)
            ax6.grid(which='major',color='k',linestyle='--',linewidth = 0.4,alpha = 0.5)
            ax6.grid(which='minor',color='k',linestyle='--',linewidth = 0.3,alpha = 0.5)
            h6, l6 = ax6.get_legend_handles_labels()
            h7, l7 = ax7.get_legend_handles_labels()
            ax6.legend(h6+h7, l6+l7, ncol = 2, loc = 'upper left', framealpha = 0.7)
            plt.tight_layout()

            ### save fig as png
            pngfilename = img_outdir + "/" + str(filenum).zfill(4) + '.png'
            fig.savefig(pngfilename, pad_inches = 0.05)
            filenum += 1
    width = 1630
    height = 1000
    images = sorted(glob.glob(img_outdir + "/*.png"))
    fourcc = cv2.VideoWriter_fourcc('m','p','4','v')
    video  = cv2.VideoWriter(file, fourcc, print_FPS, (width, height)) # 15FPS
    
    for i in range(len(images)):
        img = cv2.imread(images[i])
        img = cv2.resize(img,(width,height))
        video.write(img) 
    video.release()

def OUTPUT_CSV(TIME_SHERIES_DATA, filename, t_start, t_end):
    # target_ndarray = np.empty((t_end - t_start, 10))
    # target_ndarray[:, 0] = TIME_SHERIES_DATA['TIME'][t_start:t_end].date()
    date      = []
    time      = []
    latitude  = []
    longitude = []
    for i in range(t_end - t_start):
        date.append(TIME_SHERIES_DATA['TIME'][t_start + i].date().strftime('%Y/%m/%d'))
        time.append(TIME_SHERIES_DATA['TIME'][t_start + i].time().strftime('%H:%M:%S'))
        latitude.append(CONVERT_LATLONG_FROM_D_TO_DM(TIME_SHERIES_DATA['NORTH_LATITUDE_DECIMAL'][t_start + i], 'latitude'))
        longitude.append(CONVERT_LATLONG_FROM_D_TO_DM(TIME_SHERIES_DATA['EAST_LONGITUDE_DECIMAL'][t_start + i], 'longitude'))




    df = pd.DataFrame(
        data = {
            '日付'       :pd.Series(date),
            '時刻'       :pd.Series(time),
            '緯度'       :pd.Series(latitude),
            '経度'       :pd.Series(longitude),
            'GPS方位'    :pd.Series(TIME_SHERIES_DATA['HEAD_ANGLE_GPS'][t_start:t_end]),
            'ジャイロ方位':pd.Series(TIME_SHERIES_DATA['HEAD_ANGLE_GYRO'][t_start:t_end]),
            'GPS船速'    :pd.Series(TIME_SHERIES_DATA['SHIP_SPEED_GPS'][t_start:t_end]),
            'ログ船速'   :pd.Series(TIME_SHERIES_DATA['SHIP_SPEED_LOG'][t_start:t_end]),
            '風向'      :pd.Series(TIME_SHERIES_DATA['WIND_DIRECTION_DEG'][t_start:t_end]),
            '風速'      :pd.Series(TIME_SHERIES_DATA['WIND_VELOCITY_MPS'][t_start:t_end]),
        })
    df.to_csv(filename, index = None, encoding='shift-JIS')

def OUTPUT_TRAJ(TIME_SHERIES_DATA, df_rest, filename):
    fig = plt.figure(figsize=(16, 9), dpi=100, linewidth=0, edgecolor='w')
    spec = gridspec.GridSpec(ncols=1, nrows=2,
                        # width_ratios=[1,1],
                        height_ratios = [2,1]
                        )
    ax1 = fig.add_subplot(spec[0])
    ax2 = fig.add_subplot(spec[1])

    minX_time = min(TIME_SHERIES_DATA['TIME'])
    maxX_time = max(TIME_SHERIES_DATA['TIME'])
    minY_lat  = min(TIME_SHERIES_DATA['MS_NORTH_LATITUDE_DECIMAL']) - 0.5
    maxY_lat  = max(TIME_SHERIES_DATA['MS_NORTH_LATITUDE_DECIMAL']) + 0.5
    minY_long = min(TIME_SHERIES_DATA['MS_EAST_LONGITUDE_DECIMAL']) - 0.5
    maxY_long = max(TIME_SHERIES_DATA['MS_EAST_LONGITUDE_DECIMAL']) + 0.5
    minY_U    = min(min(TIME_SHERIES_DATA['SHIP_SPEED_GPS']), min(TIME_SHERIES_DATA['SHIP_SPEED_LOG']))
    maxY_U    = max(max(TIME_SHERIES_DATA['SHIP_SPEED_GPS']), max(TIME_SHERIES_DATA['SHIP_SPEED_LOG']))
    # plot surroundings（海岸線）
    plot_terrain(ax1, minY_lat, maxY_lat, minY_long, maxY_long, color = "b", lw = 0.5)
    # plot traj
    ax1.plot(
                TIME_SHERIES_DATA['MS_EAST_LONGITUDE_DECIMAL'][:],
                TIME_SHERIES_DATA['MS_NORTH_LATITUDE_DECIMAL'][:],
                color = "k",
                linestyle ="--",
                lw = 0.8
            )
    ax1.axis('scaled')
    # plot rest point
    ax1.scatter(df_rest['Longitude'][:], df_rest['Latitude'][:], c = 'r', s = 400,alpha = 0.5, marker = '+')

    ## show grid
    lat_range  = np.arange(math.floor(minY_lat  * 10 ** 0)/(10 ** 0), math.ceil(maxY_lat  * 10 ** 0) / (10 ** 0), float(0.5))
    long_range = np.arange(math.floor(minY_long * 10 ** 0)/(10 ** 0), math.ceil(maxY_long * 10 ** 0) / (10 ** 0), float(0.5))
    for j in range(len(long_range)):
        for k in range(len(lat_range)):
            ax1.plot(long_range[j],lat_range[k],marker = "+", markersize = 5, color = 'b', alpha = 0.3)


    ax1.set_xticks(long_range)
    ax1.set_yticks(lat_range)


    ax1.set_xlim(minY_long, maxY_long)
    ax1.set_ylim(minY_lat, maxY_lat)

    ax1.xaxis.set_tick_params(rotation=90)
    ax1.yaxis.set_tick_params(rotation=0)

    ax1.set_xlabel('Long.')
    ax1.set_ylabel('Lat.')



    plt.tight_layout()
    ### ship speed plot
    # area coloring by the OS
    color_list = [
        '#84919E', # gray                 , 0:unknown
        '#005AFF', # bright blue          , 1:run
        '#FF4B00', # bright yellow red    , 2:rest
        '#03AF7A', # deep bluish green    , 3:beathing
        '#4DC4FF', # cyan                 , 4:unbeathing
        '#F6AA00', # bright yellow orange , 5:lowspeed1
        '#FFF100'  # bright yellow        , 6:lowspeed2
        ]
    for i in range(len(TIME_SHERIES_DATA['tt'])-1):
        ax2.axvspan(TIME_SHERIES_DATA['TIME'][TIME_SHERIES_DATA['tt'][i]], TIME_SHERIES_DATA['TIME'][TIME_SHERIES_DATA['tt'][i+1]], color = color_list[TIME_SHERIES_DATA['OS'][TIME_SHERIES_DATA['tt'][i]]], alpha = 0.3)
    ax2.axvspan(TIME_SHERIES_DATA['TIME'][TIME_SHERIES_DATA['tt'][-1]], TIME_SHERIES_DATA['TIME'][-1], color = color_list[TIME_SHERIES_DATA['OS'][TIME_SHERIES_DATA['tt'][-1]]], alpha = 0.3)
    ax2.plot(
        TIME_SHERIES_DATA['TIME'][:],
        TIME_SHERIES_DATA['SHIP_SPEED_GPS'][:],
        color = "r",
        lw = 1.5,
        label = 'GPS',
        linestyle='--'
    )
    ax2.plot(
        TIME_SHERIES_DATA['TIME'][:],
        TIME_SHERIES_DATA['SHIP_SPEED_LOG'][:],
        color = "b",
        lw = 0.8,
        label = 'log',
        linestyle='--'
    )
    # ax2.plot(
    #     TIME_SHERIES_DATA['TIME'][:],
    #    TIME_SHERIES_DATA['SHIP_SPEED_AVERAGE'][:],
    #     color = "k",
    #     lw = 2,
    #     label = 'ave.'
    # )
    # 操船状況の判定に使った速度（speed_source が GPS 以外のときに確認用として表示）
    spd_list = [TIME_SHERIES_DATA['SHIP_SPEED_GPS'], TIME_SHERIES_DATA['SHIP_SPEED_LOG']]
    if 'SHIP_SPEED_JUDGE' in TIME_SHERIES_DATA and not np.array_equal(TIME_SHERIES_DATA['SHIP_SPEED_JUDGE'], TIME_SHERIES_DATA['SHIP_SPEED_GPS']):
        ax2.plot(
            TIME_SHERIES_DATA['TIME'][:],
            TIME_SHERIES_DATA['SHIP_SPEED_JUDGE'][:],
            color = "k",
            lw = 1.0,
            label = 'judge'
        )
        spd_list.append(TIME_SHERIES_DATA['SHIP_SPEED_JUDGE'])
    for j in range(len(TIME_SHERIES_DATA['AIS_OFF_START'])):
        ax2.axvspan(TIME_SHERIES_DATA['AIS_OFF_START'][j], TIME_SHERIES_DATA['AIS_OFF_END'][j], color = "k", alpha = 0.5, hatch = '//')

    spd_min = min(np.amin(s) for s in spd_list)
    spd_max = max(np.amax(s) for s in spd_list)
    dist = max(spd_max - spd_min, 1.0)  # 全て同じ値(例: 全て0)でも範囲がつぶれないように
    ax2.set_ylim(spd_min - dist * 0.1, spd_max + dist * 0.1)
    ax2.set_xlim(TIME_SHERIES_DATA['TIME'][0], TIME_SHERIES_DATA['TIME'][-1])
    ax2.set_xticks(np.arange(TIME_SHERIES_DATA['TIME'][0], TIME_SHERIES_DATA['TIME'][-1], datetime.timedelta(hours = 2)))
    ax2.set_xticklabels(['00', '02', '04', '06', '08', '10', '12', '14', '16', '18', '20', '22']) # going to format

    ax2.set_ylabel('SPD[knot]')
    ax2.set_xlabel(r'$\rm{time}\,\rm{[h]}$')

    ax2.set_axisbelow(True)
    ax2.grid(which='major',color='k',linestyle='--',linewidth = 0.4,alpha = 0.5)
    ax2.grid(which='minor',color='k',linestyle='--',linewidth = 0.3,alpha = 0.5)



    plt.tight_layout()
    ax2.legend(ncol = 1, loc = 'lower right', bbox_to_anchor=(1, 1), framealpha = 0.7)

    fig.savefig(filename, pad_inches=0.05)
    plt.close()

def OUTPUT_OVERVIEW(port, ship_status, df_rest_all, upper_limit, cms, max_speed, filename):
    fig = plt.figure(figsize=(4*1.414, 4), dpi=300, linewidth=0, edgecolor='w')
    latmin = []
    latmax = []
    longmin = []
    longmax = []
    ax1 = fig.add_subplot(111)
    norm = plt.Normalize(0,max_speed)

    if len(port.target_files) == 0:
        print('OUTPUT_OVERVIEW: no target file in ' + port.name)
        plt.close()
        return

    # plot traj
    for file in tqdm.tqdm(port.target_files):
        TIME_SHERIES_DATA_REAL = INPUT_DATA(file, ship_status.Lpp, ship_status.B, ship_status.X_gps, ship_status.Y_gps, ship_status.speed_source)
        # INFO_AROUND_OS(TIME_SHERIES_DATA_REAL, target_OS, interval, min_speed, max_speed, columns_list, None)
        latmin.append(np.amin(TIME_SHERIES_DATA_REAL['MS_NORTH_LATITUDE_DECIMAL'][:]))
        latmax.append(np.amax(TIME_SHERIES_DATA_REAL['MS_NORTH_LATITUDE_DECIMAL'][:]))
        longmin.append(np.amin(TIME_SHERIES_DATA_REAL['MS_EAST_LONGITUDE_DECIMAL'][:]))
        longmax.append(np.amax(TIME_SHERIES_DATA_REAL['MS_EAST_LONGITUDE_DECIMAL'][:]))
        
        x = TIME_SHERIES_DATA_REAL['MS_EAST_LONGITUDE_DECIMAL'][:]
        y = TIME_SHERIES_DATA_REAL['MS_NORTH_LATITUDE_DECIMAL'][:]
        lines = single_line_stacks(x, y)

        slope_cmap = TIME_SHERIES_DATA_REAL.get('SHIP_SPEED_JUDGE', TIME_SHERIES_DATA_REAL['SHIP_SPEED_GPS'])[1::2].copy()  # 判定に使った速度で色分け
        for i in range(len(slope_cmap)):
            if slope_cmap[i] >= max_speed:
                slope_cmap[i] = max_speed
        lc = LineCollection(lines, cmap=cm.cividis_r, array=slope_cmap, linestyle ="--", lw = 0.8, alpha = 0.5, norm = norm, zorder = 1)
        line = ax1.add_collection(lc)



        #             )
    if port.name.strip('_') == 'all':
        minY_lat  = np.amin(latmin) - 1.0
        maxY_lat  = np.amax(latmax) + 1.0
        minY_long = np.amin(longmin) - 1.0
        maxY_long = np.amax(longmax) + 1.0
    else:
        minY_lat  = port.minY_lat
        maxY_lat  = port.maxY_lat
        minY_long = port.minY_long
        maxY_long = port.maxY_long

    # plot surroundings（海岸線）: 表示範囲が決まってから描く
    plot_terrain(ax1, minY_lat, maxY_lat, minY_long, maxY_long, color = "k", lw = 0.5, zorder = 0)

    ## plot rest point
    # cut the upper limit（修正: 元は df_rest_all 自体を書き換えていたため、コピーに対して処理）
    resttime = np.minimum(df_rest_all['time[min]'].to_numpy(dtype=float), upper_limit)

    mappable = ax1.scatter(df_rest_all['Longitude'][:], df_rest_all['Latitude'][:], c = resttime, cmap = cms, s = 400,alpha = 0.5, marker = '+', zorder = 2)
    # cbar = fig.colorbar(mappable, ax=ax1, ticks = [10, 60, 120])

    # cbar.ax.set_ylim(10,120)  
    # cbar.ax.set_yticklabels(['10', '60', '≥120'])  # vertically oriented colorbar

    ax1.axis('scaled')

    ## show grid
    lat_range  = np.arange(math.floor(minY_lat  * 10 ** port.gridspace)/(10 ** port.gridspace), math.ceil(maxY_lat  * 10 ** port.gridspace) / (10 ** port.gridspace), float(1.0 * 10 ** (-port.gridspace)))
    long_range = np.arange(math.floor(minY_long * 10 ** port.gridspace)/(10 ** port.gridspace), math.ceil(maxY_long * 10 ** port.gridspace) / (10 ** port.gridspace), float(1.0 * 10 ** (-port.gridspace)))
    # for j in range(len(long_range)):
    #     for k in range(len(lat_range)):
    #         ax1.plot(long_range[j],lat_range[k],marker = "+", markersize = 5, color = 'b', alpha = 0.3, zorder = 3)
    ax1.set_xticks(long_range)
    ax1.set_yticks(lat_range)

    ## plot port grid and name
    if port.type == 'bay':
        for portport in port.port_list:
            r = patches.Rectangle(xy = (portport.minY_long, portport.minY_lat), width = portport.maxY_long - portport.minY_long, height = portport.maxY_lat - portport.minY_lat, ec='r', fill=False)
            ax1.add_patch(r)
            ax1.text(portport.minY_long, portport.maxY_lat, portport.showname, ha = 'left', va = 'bottom')

    ax1.set_xlim(minY_long, maxY_long)
    ax1.set_ylim(minY_lat, maxY_lat)

    ax1.xaxis.set_tick_params(rotation=90)
    ax1.yaxis.set_tick_params(rotation=0)

    ax1.set_xlabel('Long.')
    ax1.set_ylabel('Lat.')

    plt.tight_layout()

    os.makedirs(os.path.dirname(os.path.abspath(filename)), exist_ok=True)
    fig.savefig(filename, pad_inches=0.05, bbox_inches="tight")
    plt.close()
