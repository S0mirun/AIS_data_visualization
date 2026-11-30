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
from PIL import Image
import cv2
import tqdm

from Input import READ_LATLONG, CONVERT_LATLONG_FROM_D_TO_DM, INPUT_DATA #, INFO_AROUND_OS

DIR = os.path.dirname(__file__)
MAP_DIR = f"{DIR}/./mapdata"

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

def OUTPUT_FIG(TIME_SHERIES_DATA, ship_shape, berth_X, berth_Y, traj_real_X, traj_real_Y, TIME_SHERIES_DATA_REAL, plot_mode, settings, case_ID, tf, **kwargs):
    fig = plt.figure(figsize=(16.3, 10), dpi=100, linewidth=0, edgecolor='w')
    plt.subplots_adjust(wspace=0.25, hspace=0.08,left=0.1, right=0.95, bottom=0.1, top=0.95)

    # ### latitude plot
    # ax2 = fig.add_subplot(4,6,19)
    # ax2.plot(
    #     TIME_SHERIES_DATA['TIME'],
    #     TIME_SHERIES_DATA['X'],
    #     color = "r",
    #     linestyle ="--",
    #     lw = 0.5
    # )
    # ax2.set_xlabel('time')
    # ax2.set_ylabel('latitude')
    # ax2.set_xlim(min(t_sim), math.ceil(tf))
    # # ax2.set_xticks(np.arange(TIME_SHERIES_DATA['TIME'][0], TIME_SHERIES_DATA['TIME'][-1], datetime.timedelta(hours = 2)))
    # # ax2.set_xticklabels(['00', '02', '04', '06', '08', '10', '12', '14', '16', '18', '20', '22']) # going to format

    # # ax2.set_ylim(minyaxis, maxyaxis)
    # # plt.xticks(rotation= 30)
    # # plt.yticks(rotation= 30)

    # plt.grid(which='major',color='k',linestyle='--',linewidth = 0.4,alpha = 0.5)
    # plt.grid(which='minor',color='k',linestyle='--',linewidth = 0.3,alpha = 0.5)

    # ### longitude plot
    # ax3 = fig.add_subplot(4,6,20)
    # ax3.plot(
    #     TIME_SHERIES_DATA['TIME'],
    #     TIME_SHERIES_DATA['Y'],
    #     color = "r",
    #     linestyle ="--",
    #     lw = 0.5
    # )
    # ax3.set_xlabel('time')
    # ax3.set_ylabel('longitude')
    # ax3.set_xlim(min(t_sim), math.ceil(tf))
    # # ax3.set_xticks(np.arange(TIME_SHERIES_DATA['TIME'][0], TIME_SHERIES_DATA['TIME'][-1], datetime.timedelta(hours = 2)))
    # # ax3.set_xticklabels(['00', '02', '04', '06', '08', '10', '12', '14', '16', '18', '20', '22']) # going to format
    # # ax2.set_ylim(minyaxis, maxyaxis)
    # # plt.xticks(rotation= 30)
    # # plt.yticks(rotation= 30)
    # plt.grid(which='major',color='k',linestyle='--',linewidth = 0.4,alpha = 0.5)
    # plt.grid(which='minor',color='k',linestyle='--',linewidth = 0.3,alpha = 0.5)

    df = pd.read_csv(f'{MAP_DIR}/yokkaichi_csv_files/berth_xy.csv')


    ### plot mpde setting
    ZOOM_SW = 1 # 0:OFF, 1:ON

    if ZOOM_SW == 0:
        X_min = np.amin(TIME_SHERIES_DATA['Y'])
        X_max = np.amax(TIME_SHERIES_DATA['Y'])
        Y_min = np.amin(TIME_SHERIES_DATA['X'])
        Y_max = np.amax(TIME_SHERIES_DATA['X'])
        X_min -= 50 # abs(X_max - X_min) / 5
        X_max += 50 # abs(X_max - X_min) / 5
        Y_min -= 50 # abs(Y_max - Y_min) / 5
        Y_max += 100 # abs(Y_max - Y_min) / 5
    elif ZOOM_SW == 1:
        X_min = -200 # -500
        X_max = 50
        Y_min = -400 # -900
        Y_max = 100

    ax1 = fig.add_subplot(2,3,1)
    ppi=72 # points per inche 
    ax1.set_aspect("equal")

    ### plot surroundings

    ax1.fill_betweenx(
        berth_X,
        berth_Y,
        facecolor='g',
        alpha=0.3
    )
    ax1.plot(
        berth_Y,
        berth_X,
        color = "k",
        linestyle ="--",
        lw = 0.5,
        alpha = 0.8
    )
    if not settings['n_WP'] == 0 :
        ## CPのtoleranceサイズ把握・反映
        ax_length=ax1.bbox.get_points()[1][0]-ax1.bbox.get_points()[0][0]
        # dpi単位の長さをポイント単位に変換(dpiからインチ単位にし、インチからポイント単位に変換)
        ax_point = ax_length*ppi/fig.dpi
        # x軸の実スケールをポイント単位に変換
        xsize=X_max-X_min
        fact=ax_point/xsize
        # scatterのマーカーサイズは直径のポイントの二乗を描くため、実スケールの半径をポイントに変換し直径にしておく
        size = settings['d_WP_tol'][0]
        size*=2*fact

        for i in range(settings['n_WP']):
            ax1.scatter(settings['y_WP'][i], settings['x_WP'][i], color = 'g', s = size**2, alpha = 0.5, zorder = 3, lw = 0)
             #, markersize=settings['waypoint_tol']
            XX,YY = ship_shape_fix(
                    ship_shape['THETA'][:],
                    ship_shape['R'][:],
                    settings['y_WP'][i],
                    settings['x_WP'][i],
                    np.pi/2 - settings['psi_WP'][i]
                    )
            ax1.plot(XX,YY,color = "r",linestyle ="-",lw = 0.8)


    ### plot traj
    ax1.plot(
        traj_real_Y,
        traj_real_X,
        color = "k",
        linestyle ="--",
        lw = 0.5,
        label = 'real'
    )
    ax1.plot(
        TIME_SHERIES_DATA['Y'],
        TIME_SHERIES_DATA['X'],
        color = "r",
        linestyle ="--",
        lw = 0.5,
        label = 'CMA-ES'
    )
    ### plot ship shape
    ni = 0
    for i in range(len(traj_real_X)):
        XX,YY = ship_shape_fix(
            ship_shape['THETA'][:],
            ship_shape['R'][:],
            traj_real_Y[ni],
            traj_real_X[ni],
            np.pi/2 - TIME_SHERIES_DATA_REAL['psi'][i]
            )
        ni +=1
        ax1.plot(XX,YY,color = "k",linestyle ="-",lw = 0.8, zorder = 2)

    ### plot ship shape
    for i in range(len(TIME_SHERIES_DATA['TIME'])):
        if i % ship_shape['INTERVAL'] == 1:
            XX,YY = ship_shape_fix(
                ship_shape['THETA'][:],
                ship_shape['R'][:],
                TIME_SHERIES_DATA['Y'][i],
                TIME_SHERIES_DATA['X'][i],
                np.pi/2 - TIME_SHERIES_DATA['psi'][i]
                )
            ax1.plot(XX,YY,color = "r",linestyle ="-",lw = 0.8, zorder = 2)
    XX,YY = ship_shape_fix(
        ship_shape['THETA'][:],
        ship_shape['R'][:],
        TIME_SHERIES_DATA['Y'][-1],
        TIME_SHERIES_DATA['X'][-1],
        np.pi/2 - TIME_SHERIES_DATA['psi'][-1]
        )
    ax1.plot(XX,YY,color = "r",linestyle ="-",lw = 0.8, zorder = 2)


    ax1.axis('scaled')



    # ax1.legend(bbox_to_anchor=(0, -0.25), loc='upper left', borderaxespad=0, fontsize=18)
    plt.grid(which='major',color='k',linestyle='--',linewidth = 0.4,alpha = 0.5)
    plt.grid(which='minor',color='k',linestyle='--',linewidth = 0.3,alpha = 0.5)

    ax1.set_xlabel(r'$y\,\rm{[m]}$')
    ax1.set_ylabel(r'$x\,\rm{[m]}$')



    ax1.set_xlim(X_min,X_max)
    ax1.set_ylim(Y_min,Y_max)
    ax1.text(X_max, Y_max-10, 'time = ' + str(round(tf, 3)) + ' [s] ', va = 'top', ha = 'right')
    if settings['wind_sw'] == 1:
        center_x =  X_max - 200
        center_y =  Y_min + 200
        size = (X_max - X_min)/10
        start_x = center_x + size * np.cos(np.pi/2-settings['windd'])
        start_y = center_y + size * np.sin(np.pi/2-settings['windd'])
        end_x = center_x - size * np.cos(np.pi/2-settings['windd'])
        end_y = center_y - size * np.sin(np.pi/2-settings['windd'])
        ax1.annotate('',
        xy = (end_x, end_y), size = 15, xytext = (start_x, start_y),
            color = "k", arrowprops = dict())
        ax1.text(center_x, center_y-(Y_max-Y_min)/10,str(settings['windv'])+ r'$\rm{[m/s]}$', va = 'bottom', ha = 'center')

    # ax1.set_xlim(np.amin(TIME_SHERIES_DATA['Y']),np.amax(TIME_SHERIES_DATA['Y']))
    # ax1.set_ylim(np.amin(TIME_SHERIES_DATA['X']),np.amax(TIME_SHERIES_DATA['X']))

    # ax1.ticklabel_format(style='plain',axis='x')
    # ax1.ticklabel_format(style='plain',axis='y')
    ax1.set_xticks(np.arange(X_min, X_max + 10, 100))
    ax1.set_yticks(np.arange(Y_min, Y_max + 10, 100))
    ax1.set_xticklabels(np.arange(X_min, X_max + 10, 100))
    ax1.set_yticklabels(np.arange(Y_min, Y_max + 10, 100))


    ax1.xaxis.set_tick_params(rotation=45)
    ax1.yaxis.set_tick_params(rotation=45)

    
    t_sim = np.arange(0, 60*len(TIME_SHERIES_DATA_REAL['psi']), 60)
    ### head angle plot
    ax4 = fig.add_subplot(4,3,8)
    for i in range(len(TIME_SHERIES_DATA['psi'])):
        while True:
            if TIME_SHERIES_DATA['psi'][i] >= np.pi:
                TIME_SHERIES_DATA['psi'][i] -= 2*np.pi
            elif TIME_SHERIES_DATA['psi'][i] < -np.pi:
                TIME_SHERIES_DATA['psi'][i] += 2*np.pi
            else:
                break
    ax4.plot(
        TIME_SHERIES_DATA['TIME'],
        np.rad2deg( TIME_SHERIES_DATA['psi']),
        color = "r",
        linestyle ="-",
        lw = 1.0,
        label = 'CMA-ES'
    )
    # ax4.plot(
    #     t_sim,
    #     np.rad2deg(TIME_SHERIES_DATA_REAL['psi']),
    #     color = "k",
    #     linestyle ="-",
    #     lw = 1.0,
    #     label = 'real'
    # )
    ax4.axhspan(np.rad2deg(settings['end_point'][4] + settings['tolerance'][4]), np.rad2deg(settings['end_point'][4] - settings['tolerance'][4]), color = 'y', alpha = 0.5)
    # for i in range(settings['n_WP']):
    #     ax4.axhspan(np.rad2deg(settings['psi_WP'][i] + settings['psi_WP_tol'][i]), np.rad2deg(settings['psi_WP'][i] - settings['psi_WP_tol'][i]), color = 'g', alpha = 0.5)
    


    # ax4.set_xlabel('time')
    ax4.set_xticklabels([])
    ax4.set_ylabel(r'$\psi\,\rm{[deg]}$')
    ax4.set_xlim(min(t_sim), math.ceil(tf))
    # ax4.set_xticks(np.arange(TIME_SHERIES_DATA['TIME'][0], TIME_SHERIES_DATA['TIME'][-1], datetime.timedelta(hours = 2)))
    # ax4.set_xticklabels(['00', '02', '04', '06', '08', '10', '12', '14', '16', '18', '20', '22']) # going to format
    ax4.set_ylim(-180, 180)
    ax4.set_yticks([-180,0,180])

    # plt.xticks(rotation= 30)
    # plt.yticks(rotation= 30)
    plt.grid(which='major',color='k',linestyle='--',linewidth = 0.4,alpha = 0.5)
    plt.grid(which='minor',color='k',linestyle='--',linewidth = 0.3,alpha = 0.5)

    ### ship speed plot
    ax5 = fig.add_subplot(4,3,2)
    ax5.plot(
        TIME_SHERIES_DATA['TIME'],
        TIME_SHERIES_DATA['u'],
        color = "r",
        linestyle ="-",
        lw = 1.0,
        label = 'CMA-ES'
    )
    # ax5.plot(
    #     t_sim,
    #     TIME_SHERIES_DATA_REAL['u'],
    #     color = "k",
    #     linestyle ="-",
    #     lw = 1.0,
    #     label = 'real'
    # )
    ax5.axhspan(settings['end_point'][1] + settings['tolerance'][1], settings['end_point'][1] - settings['tolerance'][1], color = 'y', alpha = 0.5)
    # for i in range(settings['n_WP']):
    #     ax5.axhspan(settings['U_WP'][i] + settings['U_WP_tol'][i], settings['U_WP'][i] - settings['U_WP_tol'][i], color = 'g', alpha = 0.5)
    # ax5.set_xlabel('time')

    ### guideline plot
    GUIDELINE = np.empty(len(TIME_SHERIES_DATA['TIME']))
    

    for i in range(len(GUIDELINE)):
        distance = ((TIME_SHERIES_DATA['X'][i] - settings['end_point'][0])**2 + (TIME_SHERIES_DATA['Y'][i] - settings['end_point'][2]) ** 2)**(1/2)
        GUIDELINE[i] = 0.02750003983101221 * distance ** (0.6963643000365529) + 0.012805562064610653 * distance ** (0.617381215255239)
        GUIDELINE[i] = max(1.028888888888889, GUIDELINE[i])
    ax5.plot(
        TIME_SHERIES_DATA['TIME'],
        GUIDELINE,
        color = "m",
        linestyle ="--",
        lw = 1.0,
        label = 'Guideline'
    )
    # fill the area over the guideline
    upper_lim = np.empty(len(TIME_SHERIES_DATA['TIME']))
    speed_ymax = max(np.amax(GUIDELINE), np.amax(TIME_SHERIES_DATA['u']))*1.1
    upper_lim[:] = speed_ymax * 1.5
    ax5.fill_between(TIME_SHERIES_DATA['TIME'], GUIDELINE, upper_lim, facecolor='gray', alpha=0.5, hatch = '/')

    ax5.set_ylabel(r'$u\,\rm{[m/s]}$')
    ax5.set_xlim(min(t_sim), math.ceil(tf))
    ax5.set_ylim(-0.5, speed_ymax)
    ax5.set_xticklabels([])

    plt.grid(which='major',color='k',linestyle='--',linewidth = 0.4,alpha = 0.5)
    plt.grid(which='minor',color='k',linestyle='--',linewidth = 0.3,alpha = 0.5)

    ### vm plot
    ax6 = fig.add_subplot(4,3,5)
    ax6.plot(
        TIME_SHERIES_DATA['TIME'],
        TIME_SHERIES_DATA['vm'],
        color = "r",
        linestyle ="-",
        lw = 1.0,
    )
    # ax6.plot(
    #     t_sim,
    #     TIME_SHERIES_DATA_REAL['vm'],
    #     color = "k",
    #     linestyle ="-",
    #     lw = 1.0,
    #     label = 'real'
    # )
    ax6.axhspan(settings['end_point'][3] + settings['tolerance'][3], settings['end_point'][3] - settings['tolerance'][3], color = 'y', alpha = 0.5)

    # ax6.set_xlabel('time')
    ax6.set_ylabel(r'$v_m\,\rm{[m/s]}$')
    ax6.set_xlim(min(t_sim), math.ceil(tf))
    ax6.set_xticklabels([])
    # ax4.set_xticks(np.arange(TIME_SHERIES_DATA['TIME'][0], TIME_SHERIES_DATA['TIME'][-1], datetime.timedelta(hours = 2)))
    # ax4.set_xticklabels(['00', '02', '04', '06', '08', '10', '12', '14', '16', '18', '20', '22']) # going to format

    # plt.xticks(rotation= 30)
    # plt.yticks(rotation= 30)
    plt.grid(which='major',color='k',linestyle='--',linewidth = 0.4,alpha = 0.5)
    plt.grid(which='minor',color='k',linestyle='--',linewidth = 0.3,alpha = 0.5)

    ### r plot
    ax7 = fig.add_subplot(4,3,11)
    ax7.plot(
        TIME_SHERIES_DATA['TIME'],
        np.rad2deg(TIME_SHERIES_DATA['r']),
        color = "r",
        linestyle ="-",
        lw = 1.0,
    )
    # ax7.plot(
    #     t_sim,
    #     np.rad2deg(TIME_SHERIES_DATA_REAL['r']),
    #     color = "k",
    #     linestyle ="-",
    #     lw = 1.0,
    #     label = 'real'
    # )
    ax7.axhspan(np.rad2deg(settings['end_point'][5] + settings['tolerance'][5]), np.rad2deg(settings['end_point'][5] - settings['tolerance'][5]), color = 'y', alpha = 0.5)
    # for i in range(settings['n_WP']):
    #     ax7.axhspan(np.rad2deg(settings['r_WP'][i] + settings['r_WP_tol'][i]), np.rad2deg(settings['r_WP'][i] - settings['r_WP_tol'][i]), color = 'g', alpha = 0.5)



    ax7.set_xlabel(r'$\rm{time}\,\rm{[s]}$')
    ax7.set_ylabel(r'$r\,\rm{[deg/s]}$')
    ax7.set_xlim(min(t_sim), math.ceil(tf))
    # ax4.set_xticks(np.arange(TIME_SHERIES_DATA['TIME'][0], TIME_SHERIES_DATA['TIME'][-1], datetime.timedelta(hours = 2)))
    # ax4.set_xticklabels(['00', '02', '04', '06', '08', '10', '12', '14', '16', '18', '20', '22']) # going to format
    # plt.xticks(rotation= 30)
    # plt.yticks(rotation= 30)
    plt.grid(which='major',color='k',linestyle='--',linewidth = 0.4,alpha = 0.5)
    plt.grid(which='minor',color='k',linestyle='--',linewidth = 0.3,alpha = 0.5)

    ### delta plot
    ax8 = fig.add_subplot(4,3,3)
    
    ax8.plot(
        TIME_SHERIES_DATA['TIME'],
        np.rad2deg(TIME_SHERIES_DATA['delta']),
        color = "b",
        linestyle ="--",
        lw = 1.0,
        label = 'command'
    )
    ax8.plot(
        TIME_SHERIES_DATA['TIME'],
        np.rad2deg(TIME_SHERIES_DATA['delta_real']),
        color = "r",
        linestyle ="-",
        lw = 1.0,
        label = 'actual'
    )

    # ax8.set_xlabel('time')
    ax8.legend(loc = 'lower left', ncol = 2, framealpha = 0.7)
    ax8.set_xticklabels([])
    ax8.set_ylabel(r'$δ\,\rm{[deg]}$')
    ax8.set_xlim(min(t_sim), math.ceil(tf))
    # ax4.set_xticks(np.arange(TIME_SHERIES_DATA['TIME'][0], TIME_SHERIES_DATA['TIME'][-1], datetime.timedelta(hours = 2)))
    # ax4.set_xticklabels(['00', '02', '04', '06', '08', '10', '12', '14', '16', '18', '20', '22']) # going to format

    # plt.xticks(rotation= 30)
    # plt.yticks(rotation= 30)
    plt.grid(which='major',color='k',linestyle='--',linewidth = 0.4,alpha = 0.5)
    plt.grid(which='minor',color='k',linestyle='--',linewidth = 0.3,alpha = 0.5)

    ### n_prop plot
    ax9 = fig.add_subplot(4,3,6)
    ax9.plot(
        TIME_SHERIES_DATA['TIME'],
        np.rad2deg(TIME_SHERIES_DATA['n_prop']),
        color = "b",
        linestyle ="--",
        lw = 1.0,
        label = 'command'
    )
    ax9.plot(
        TIME_SHERIES_DATA['TIME'],
        np.rad2deg(TIME_SHERIES_DATA['n_prop_real']),
        color = "r",
        linestyle ="-",
        lw = 1.0,
        label = 'actual'
    )
    ax9.legend(loc = 'lower left', ncol = 2, framealpha = 0.7)
    # ax9.set_xlabel('time')
    ax9.set_xticklabels([])
    ax9.set_ylabel(r'$n\,\rm{[rpm]}$')
    ax9.set_xlim(min(t_sim), math.ceil(tf))
    # ax4.set_xticks(np.arange(TIME_SHERIES_DATA['TIME'][0], TIME_SHERIES_DATA['TIME'][-1], datetime.timedelta(hours = 2)))
    # ax4.set_xticklabels(['00', '02', '04', '06', '08', '10', '12', '14', '16', '18', '20', '22']) # going to format

    # plt.xticks(rotation= 30)
    # plt.yticks(rotation= 30)
    plt.grid(which='major',color='k',linestyle='--',linewidth = 0.4,alpha = 0.5)
    plt.grid(which='minor',color='k',linestyle='--',linewidth = 0.3,alpha = 0.5)

    ### n_bt plot
    ax10 = fig.add_subplot(4,3,9)
    ax10.plot(
        TIME_SHERIES_DATA['TIME'],
        np.rad2deg(TIME_SHERIES_DATA['n_bt']),
        color = "r",
        linestyle ="-",
        lw = 1.0,
    )

    # ax10.set_xlabel('time')
    ax10.set_xticklabels([])
    ax10.set_ylabel(r'$n_{\rm{bt}}\,\rm{[rpm]}$')
    ax10.set_xlim(min(t_sim), math.ceil(tf))
    # ax4.set_xticks(np.arange(TIME_SHERIES_DATA['TIME'][0], TIME_SHERIES_DATA['TIME'][-1], datetime.timedelta(hours = 2)))
    # ax4.set_xticklabels(['00', '02', '04', '06', '08', '10', '12', '14', '16', '18', '20', '22']) # going to format

    # plt.xticks(rotation= 30)
    # plt.yticks(rotation= 30)
    plt.grid(which='major',color='k',linestyle='--',linewidth = 0.4,alpha = 0.5)
    plt.grid(which='minor',color='k',linestyle='--',linewidth = 0.3,alpha = 0.5)

    # ### n_st plot
    # ax11 = fig.add_subplot(4,3,12)
    # ax11.plot(
    #     TIME_SHERIES_DATA['TIME'],
    #     np.rad2deg(TIME_SHERIES_DATA['n_st']),
    #     color = "r",
    #     linestyle ="-",
    #     lw = 1.0,
    # )

    # # ax11.set_xlabel('time')
    # # ax11.set_xticklabels([])
    # ax11.set_ylabel(r'$n_{\rm{st}}\,\rm{[rpm]}$')
    # ax11.set_xlabel(r'$\rm{time}\,\rm{[s]}$')
    # ax11.set_xlim(min(t_sim), math.ceil(tf))
    # # ax4.set_xticks(np.arange(TIME_SHERIES_DATA['TIME'][0], TIME_SHERIES_DATA['TIME'][-1], datetime.timedelta(hours = 2)))
    # # ax4.set_xticklabels(['00', '02', '04', '06', '08', '10', '12', '14', '16', '18', '20', '22']) # going to format

    # # plt.xticks(rotation= 30)
    # # plt.yticks(rotation= 30)
    # plt.grid(which='major',color='k',linestyle='--',linewidth = 0.4,alpha = 0.5)
    # plt.grid(which='minor',color='k',linestyle='--',linewidth = 0.3,alpha = 0.5)

    ### wind direction and speed plot
    # ax6 = fig.add_subplot(5,2,10)
    # ax6.plot(
    #     TIME_SHERIES_DATA['TIME'],
    #     TIME_SHERIES_DATA['WIND_DIRECTION_DEG'],
    #     color = "r",
    #     linestyle ="--",
    #     lw = 0.5,
    #     label = 'direction'
    # )
    # ax6.twinx().plot(
    #     TIME_SHERIES_DATA['TIME'],
    #     TIME_SHERIES_DATA['WIND_VELOCITY_MPS'],
    #     color = "b",
    #     linestyle ="--",
    #     lw = 0.5,
    #     label = 'velocity'
    # )
    # ax6.set_xlabel('time')
    # ax6.set_ylabel('wind')
    # ax6.set_xlim(min(t_sim), math.ceil(tf))
    # ax6.set_xticks(np.arange(TIME_SHERIES_DATA['TIME'][0], TIME_SHERIES_DATA['TIME'][-1], datetime.timedelta(hours = 2)))
    # ax6.set_xticklabels(['00', '02', '04', '06', '08', '10', '12', '14', '16', '18', '20', '22']) # going to format
    # ax6.set_ylim(0, 360)
    # ax6.set_yticks([0,180,360])

    # # plt.xticks(rotation= 30)
    # # plt.yticks(rotation= 30)
    # plt.grid(which='major',color='k',linestyle='--',linewidth = 0.4,alpha = 0.5)
    # plt.grid(which='minor',color='k',linestyle='--',linewidth = 0.3,alpha = 0.5)
    if kwargs['savedir']:
        savename = kwargs['savedir'] + 'case' + str(case_ID)
    else:
        savename = 'Output/CMA-ES/case' + str(case_ID)

    fig.savefig(savename + '.png', pad_inches=0.05)

def ship_shape_fix(shape, r, x, y, psi):
    x_fix = np.cos(shape[:] + psi) * r[:] + x
    y_fix = np.sin(shape[:] + psi) * r[:] + y
    return x_fix, y_fix

def OUTPUT_MOVIE(TIME_SHERIES_DATA, ship_shape, img_outdir, print_interval, print_FPS, file, case_ID, t_start, t_end, map_chip):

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

            # plot surroundings
            for j in range(len(map_chip)):
                berth_EAST_LONGITUDE, berth_NORTH_LATITUDE = READ_LATLONG(f'{MAP_DIR}/csv/{map_chip[j]}_LATLONG.csv')
                ax1.fill_betweenx(
                    berth_NORTH_LATITUDE, 
                    berth_EAST_LONGITUDE,
                    facecolor='b', 
                    alpha=0.3
                )
                ax1.plot(
                    berth_EAST_LONGITUDE,
                    berth_NORTH_LATITUDE,
                    color = "k",
                    linestyle ="-",
                    lw = 0.5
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
                'wind velocity(mps)    = ' + str(TIME_SHERIES_DATA['SHIP_SPEED_GPS'][i]) + ' \n' +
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

def OUTPUT_TRAJ(TIME_SHERIES_DATA, map_chip, df_rest, filename):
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
    # plot surroundings

    df_todouhuken = pd.read_csv(f"{MAP_DIR}/csv/todouhuken.csv",  names = ['todouhuken', 'Latitude', 'Longitude'])
    for i in range(len(df_todouhuken['todouhuken'])):
        ax1.plot(df_todouhuken['Longitude'][i], df_todouhuken['Latitude'][i], marker = '.', color = 'k')
        if (minY_long <= df_todouhuken['Longitude'][i] <= maxY_long) and (minY_lat <= df_todouhuken['Latitude'][i] <= maxY_lat):
            ax1.text(df_todouhuken['Longitude'][i], df_todouhuken['Latitude'][i], df_todouhuken['todouhuken'][i], ha = 'center', va = 'bottom')

    for i in range(len(map_chip)):
        berth_EAST_LONGITUDE, berth_NORTH_LATITUDE = READ_LATLONG(f'{MAP_DIR}/csv/{map_chip[i]}_LATLONG.csv')
        ax1.fill_betweenx(
            berth_NORTH_LATITUDE, 
            berth_EAST_LONGITUDE,
            facecolor='b', 
            alpha=0.3
        )
        ax1.plot(
            berth_EAST_LONGITUDE,
            berth_NORTH_LATITUDE,
            color = "k",
            linestyle ="-",
            lw = 0.5
        )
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
    for j in range(len(TIME_SHERIES_DATA['AIS_OFF_START'])):
        ax2.axvspan(TIME_SHERIES_DATA['AIS_OFF_START'][j], TIME_SHERIES_DATA['AIS_OFF_END'][j], color = "k", alpha = 0.5, hatch = '//')

    dist = max(
        abs(np.amax(TIME_SHERIES_DATA['SHIP_SPEED_GPS'][:]) - np.amin(TIME_SHERIES_DATA['SHIP_SPEED_GPS'][:])),
        abs(np.amax(TIME_SHERIES_DATA['SHIP_SPEED_LOG'][:]) - np.amin(TIME_SHERIES_DATA['SHIP_SPEED_LOG'][:]))
    )
    ax2.set_ylim(
        min(np.amin(TIME_SHERIES_DATA['SHIP_SPEED_GPS'][:]), np.amin(TIME_SHERIES_DATA['SHIP_SPEED_LOG'][:])) - dist * 0.1,
        max(np.amax(TIME_SHERIES_DATA['SHIP_SPEED_GPS'][:]), np.amax(TIME_SHERIES_DATA['SHIP_SPEED_LOG'][:])) + dist * 0.1
        )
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

def OUTPUT_OVERVIEW(port, map_chip, ship_status, df_rest_all, upper_limit, cms, files_num, target_OS, interval, min_speed, max_speed, columns_list):
    fig = plt.figure(figsize=(4*1.414, 4), dpi=300, linewidth=0, edgecolor='w')
    latmin = []
    latmax = []
    longmin = []
    longmax = []
    ax1 = fig.add_subplot(111)
    norm = plt.Normalize(0,max_speed)

    for i in range(len(map_chip)):
        berth_EAST_LONGITUDE, berth_NORTH_LATITUDE = READ_LATLONG(f'{MAP_DIR}/csv/{map_chip[i]}_LATLONG.csv')
        ax1.fill_betweenx(
            berth_NORTH_LATITUDE, 
            berth_EAST_LONGITUDE,
            facecolor='gray', 
            alpha=0.3
        )
        ax1.plot(
            berth_EAST_LONGITUDE,
            berth_NORTH_LATITUDE,
            color = "k",
            linestyle ="-",
            lw = 0.5
        )
    # plot traj
    for file in tqdm.tqdm(port.target_files):
        TIME_SHERIES_DATA_REAL = INPUT_DATA(file, ship_status.Lpp, ship_status.B)
        # INFO_AROUND_OS(TIME_SHERIES_DATA_REAL, target_OS, interval, min_speed, max_speed, columns_list, None)
        latmin.append(np.amin(TIME_SHERIES_DATA_REAL['MS_NORTH_LATITUDE_DECIMAL'][:]))
        latmax.append(np.amax(TIME_SHERIES_DATA_REAL['MS_NORTH_LATITUDE_DECIMAL'][:]))
        longmin.append(np.amin(TIME_SHERIES_DATA_REAL['MS_EAST_LONGITUDE_DECIMAL'][:]))
        longmax.append(np.amax(TIME_SHERIES_DATA_REAL['MS_EAST_LONGITUDE_DECIMAL'][:]))
        
        x = TIME_SHERIES_DATA_REAL['MS_EAST_LONGITUDE_DECIMAL'][:]
        y = TIME_SHERIES_DATA_REAL['MS_NORTH_LATITUDE_DECIMAL'][:]
        lines = single_line_stacks(x, y)

        slope_cmap = TIME_SHERIES_DATA_REAL['SHIP_SPEED_GPS'][1::2]
        for i in range(len(slope_cmap)):
            if slope_cmap[i] >= max_speed:
                slope_cmap[i] = max_speed
        lc = LineCollection(lines, cmap=cm.cividis_r, array=slope_cmap, linestyle ="--", lw = 0.8, alpha = 0.5, norm = norm, zorder = 1)
        line = ax1.add_collection(lc)



        #             )
    if port.name == '_all':
        minY_lat  = np.amin(latmin) - 1.0
        maxY_lat  = np.amax(latmax) + 1.0
        minY_long = np.amin(longmin) - 1.0
        maxY_long = np.amax(longmax) + 1.0
    else:
        minY_lat  = port.minY_lat
        maxY_lat  = port.maxY_lat
        minY_long = port.minY_long
        maxY_long = port.maxY_long



    ## plot rest point
    # cut the upper limit
    resttime = df_rest_all.iloc[:, 3][:]
    for i in range(len(df_rest_all['time[min]'])):
        if resttime[i] >= upper_limit:
            resttime[i] = upper_limit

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

    fig.savefig('real_traj/DXT/' + 'overview' + port.name + '_5.png', pad_inches=0.05, bbox_inches="tight")
    plt.close()




