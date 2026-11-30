###
###　座標系の方位角をさまざまに変えながら、有効な相関係数を得られる座標系と、そこから回帰的に参考の航路を取得する
###
#%%
### 必要モジュールをインポート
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
# import japanize_matplotlib
import matplotlib.cm as cm
import matplotlib.patches as patches
import seaborn as sns
import pickle
from scipy import interpolate
import matplotlib.patches as mpatches



from Input import INPUT_DATA2, READ_LATLONG, GET_BERTHING_DATA, pickle_dump, pickle_load
from subroutine import overall, sakai_bay, yokkaichi_bay, Tokyo_bay, else_bay
from subroutine import convert_to_xy, map_chip, ship_status, latlon_parameter
from subroutine import INTERPOLATE, distance, speed_integral, SPEED_AVE_SD, cal_cc, RENEWXYLIM, expand_lim, GETFINAL, RotateAroundOriginal

from subroutine import kts2mps, mps2kts

## matplotlib初期設定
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

### 初期設定
## 対象とする港を決定
target_port = sakai_bay.port1A
## 対象港の着桟データを抽出
dirname = 'real_traj/DXT/csv/'
files = glob.glob(dirname + target_port.name + '/*' + '.csv')
## その他
# ディレクトリの設定
# make directory to save figures
savedirroot = 'real_traj/DXT/CPalgo2'
os.makedirs(savedirroot, exist_ok=True)
savedir = savedirroot + '/' + target_port.name
os.makedirs(savedir, exist_ok=True)
# 量、配列の設定
WF_Y_ARRAY      = np.empty(len(files))
upper_limit     = ship_status.Lpp*20
dx              = 10 # [s]
dx_range_base   = np.arange(-10 * np.floor(ship_status.Lpp*20/10), 10 * np.floor(ship_status.Lpp*20/10 + dx/10), dx)
tmp             = np.empty((len(dx_range_base), 1))
tmp[:,0]        = dx_range_base
dx_range_df     = pd.DataFrame(data = tmp, columns=['x[m]'])

ParallelXY = np.empty((len(files), 3)) # X, Y, psi
#cmapの設定
cm = plt.get_cmap("coolwarm")

# 座標系を設定する際の、基準座標系に対する角度（座標角度）の刻み幅
DeltaAngleCoord = np.deg2rad(5.0)  #[rad]
# 座標角度の上下限設定→着桟データ依存にする可能性あり
MinAngleCoord  = np.deg2rad(0.0) #[rad]
MaxAngleCoord  = np.deg2rad(0.0)  #[rad]
# 座標角度の配列
AngleCoord = np.arange(MinAngleCoord, MaxAngleCoord + DeltaAngleCoord / 10, DeltaAngleCoord)

cc  = np.empty((len(dx_range_base), len(AngleCoord)))
fit = np.empty((len(dx_range_base), 2, len(AngleCoord)))

# fix the very small error around 0.0 [rad]
check = 0
for i in range(len(AngleCoord)):
    if abs(AngleCoord[i]) < 1e-10:
        AngleCoord[i] = 0
        check = 1
if check == 0:
    print('!!CAUTION!!')
    print('There may be no "base angle" (= 0[rad]) in AngleCoord.')
    print('Check DeltaAngleCoord, MinAngleCoord and MaxAngleCoord. abs of Min. must be multiplied number of Delta.')

### 終了条件(座標、方位)を取得→終了条件での座標を原点、終了条件での方位を0度としてXY直交座標を設定（Y軸は右舷側正、角度は時計回り正）
## 終了条件の取得
path_berth = 'real_traj/DXT/coordinates_of_port/' + target_port.name + '.csv'
is_file = os.path.isfile(path_berth)
# すでに取得している場合
if is_file:
    pass
# 新規取得する場合
else:
    print('There is no information of final condition')
    print('try to get the final condition from df_rest_all and output to csv file')
    df_rest_all = pickle_load('./optoutput/df_rest_all.pickle')
    GETFINAL(df_rest_all, files, path_berth)

df_berth = pd.read_csv(path_berth)

### 様々な座標系において、cc(相関係数)を縦軸、Xを横軸としたcc-Xグラフを作成
for Ai in tqdm.tqdm(range(len(AngleCoord))):
    Angle_i         = AngleCoord[Ai]
    # reset array
    dx_range_df = pd.DataFrame(data = tmp, columns=['x[m]'])

    for file_i in range(len(files)):
        file_id = Path(files[file_i]).stem
        file_id = file_id.split('_')[0] + file_id.split('_')[1]
        date_id = datetime.datetime.strptime(file_id, '%Y%m%d%H%M')

        # input the day's data from csv
        TIME_SHERIES_DATA = INPUT_DATA2(files[file_i], ship_status.Lpp, ship_status.B)
        for i in range(len(TIME_SHERIES_DATA['TIME'][:])):
            if date_id == TIME_SHERIES_DATA['TIME'][i]:
                t0_i = i
                break
        TIME_RELATIVE = np.zeros(len(TIME_SHERIES_DATA['TIME']), dtype = 'int')
        for i in range(len(TIME_RELATIVE)):
            TIME_RELATIVE[i] = i - t0_i
        latlon = np.empty((len(TIME_SHERIES_DATA['MS_NORTH_LATITUDE_DECIMAL']), 2))
        latlon[:, 0] = TIME_SHERIES_DATA['MS_NORTH_LATITUDE_DECIMAL'][:]
        latlon[:, 1] = TIME_SHERIES_DATA['MS_EAST_LONGITUDE_DECIMAL'][:]
        latlon_df = pd.DataFrame(data = latlon, columns= ['latitude', 'longitude'])
        xy = convert_to_xy(latlon_df, df_berth['Latitude'][0], df_berth['Longitude'][0], df_berth['Psi[deg]'][0] + np.rad2deg(Angle_i))
        xy = xy.values

        # get data of wind average
        wind_d_tmp = np.empty(len(TIME_SHERIES_DATA['MS_NORTH_LATITUDE_DECIMAL']))
        tmp_x      = np.empty(len(TIME_SHERIES_DATA['MS_NORTH_LATITUDE_DECIMAL']))
        tmp_y      = np.empty(len(TIME_SHERIES_DATA['MS_NORTH_LATITUDE_DECIMAL']))
        for i in range(len(wind_d_tmp)):
            wind_d_tmp[i] = np.rad2deg(np.arctan2(np.sin(np.deg2rad(TIME_SHERIES_DATA['WIND_DIRECTION_DEG'][i] - (df_berth['Psi[deg]'][0]+np.rad2deg(Angle_i)))), np.cos(np.deg2rad(TIME_SHERIES_DATA['WIND_DIRECTION_DEG'][i] - (df_berth['Psi[deg]'][0]+np.rad2deg(Angle_i))))))

        ### 方位角と進行方向ベクトルの差から、並行着桟位置を推定する。
        if Angle_i == 0.0:
            # 新たにCOGを求める。
            COG = np.empty(len(TIME_SHERIES_DATA['MS_NORTH_LATITUDE_DECIMAL'])-1)
            HDG = np.empty(len(TIME_SHERIES_DATA['MS_NORTH_LATITUDE_DECIMAL'])-1)
            for i in range(len(COG)):
                COG[i] = np.arctan2((xy[i+1,1] - xy[i,1]), (xy[i+1,0] - xy[i,0]))
            HDG[:] = np.deg2rad(TIME_SHERIES_DATA['HEAD_ANGLE_GYRO'][:-1] - df_berth['Psi[deg]'][0])
            ErrorHDGCOG = np.empty(len(TIME_SHERIES_DATA['MS_NORTH_LATITUDE_DECIMAL'])-1)
            # ErrorHDGCOG[:] = np.deg2rad(TIME_SHERIES_DATA['HEAD_ANGLE_GYRO'][:-1] - np.rad2deg(COG[:])) # [rad]
            ErrorHDGCOG[:] = np.arctan2(np.sin(HDG[:] - COG[:]), np.cos(HDG[:] - COG[:]))
            ParallelXY[file_i, :2] = xy[0,:]
            for i in range(len(ErrorHDGCOG)-1):
                if (np.cos(ErrorHDGCOG[i]) <= 2**(1/2)/2) and (((xy[i,0] - xy[-1,0])**2 + (xy[i,1] - xy[-1,1])**2)**(1/2) <= 2 * ship_status.B):
                    ParallelXY[file_i, :2] = xy[i,:]
                    ParallelXY[file_i, 2]  = TIME_SHERIES_DATA['HEAD_ANGLE_GYRO'][i] - df_berth['Psi[deg]'][0]
                    break
            if ParallelXY[file_i,0] == xy[0,0] and ParallelXY[file_i,1] == xy[0,1]:
                print('!!! Caution !!!')
                print('The parallel position is same as start position. Check ErrorHDGCOG.')

        # classify the trajectories by the wind direction
        for i in range(len(tmp_x)):
            tmp_x[i] = np.cos(np.deg2rad(wind_d_tmp[i]))
            tmp_y[i] = np.sin(np.deg2rad(wind_d_tmp[i]))
        tmp_x_ave = np.mean(tmp_x)
        tmp_y_ave = np.mean(tmp_y)
        # wind_d_ave = np.rad2deg(np.arctan2(tmp_y_ave, tmp_x_ave))

        wind_v_ave = np.mean(TIME_SHERIES_DATA['WIND_VELOCITY_MPS'][:])
        # calculate the Y component of average wind
        WF_Y = wind_v_ave * tmp_y_ave
        WF_Y_ARRAY[file_i] = WF_Y
        # fitting the range of force to that of colormap 
        limit = 5.0
        if abs(WF_Y) >= limit:
            color_id_WF_Y = np.sign(WF_Y) * limit
            # print('limitter active')
            # print(WF_Y)
        else:
            color_id_WF_Y = WF_Y
        color_id_WF_Y = color_id_WF_Y * (0.5/limit) + 0.5
        traj_color = np.array([cm(color_id_WF_Y)])

        f = interpolate.interp1d(xy[:,0], xy[:,1], kind='linear')
        dx_range = np.arange(10 * np.ceil(np.amin(xy[:,0])/10),10 * np.floor(np.amax(xy[:,0])/10) + dx/10, dx)
        Y_INT = f(dx_range)


        Y_df = pd.DataFrame(
        data={'x[m]': dx_range,
            str(file_i): Y_INT}
        )

        dx_range_df = pd.merge(dx_range_df, Y_df, on='x[m]', how='outer', sort = True)
    InterpolatedXY = dx_range_df.values

    LowLimId  = np.where(InterpolatedXY[:,0] == -10 * np.floor(ship_status.Lpp*20/10))
    HighLimId = np.where(InterpolatedXY[:,0] ==  10 * np.floor(ship_status.Lpp*20/10))

    InterpolatedXY = InterpolatedXY[LowLimId[0][0]:HighLimId[0][0] + 1, :]

    ## cal the correlation coefficient between the path length and Y [m]
    fig_cc = plt.figure(figsize=(4*1.414, 4), dpi=300, linewidth=0, edgecolor='w')
    ax_cc = fig_cc.add_subplot(111)
    for j in tqdm.tqdm(range(len(InterpolatedXY))):
        plot = False
        # if abs(InterpolatedXY[j,0]) <= 100:
        #     plot = True
        # else:
        #     plot = False
        cc[j, Ai], fit[j,:, Ai] = cal_cc(WF_Y_ARRAY, InterpolatedXY[j, 1:], str(int(InterpolatedXY[j,0])) + '[m]', savedir, Angle_i, plot = plot)

    ax_cc.plot(InterpolatedXY[:,0], cc[:, Ai], color = 'k', lw = 1.5, zorder = 3)
    # for k in range(len(cc)):
    #     if cc[k, Ai] >= 0.7:
    #         ax_cc.scatter(InterpolatedXY[k,0], cc[k, Ai], s = 10, color = 'olive', zorder = 3)
    # ax_cc.hlines(0.7, xmin = -1050, xmax = 20, ls = '--', lw = 0.5, zorder = 0)
    # ax_cc.scatter(InterpolatedXY[:,0], cc[:,Ai])

    # cc_max = np.amax(cc[:, Ai])
    # for j in range(len(cc)):
    #     if cc[j, Ai] == cc_max:
    #         cc_max_d = j
    #         break
    # ax_cc.vlines(x = dx_range[cc_max_d], ymin = -1, ymax = 1, lw = 0.8, ls = '--')
    # ax_cc.hlines(y = cc_max, xmin = xmin2, xmax = xmax2, lw = 0.8, ls = '--')
    # ax_cc.text(dx_range[cc_max_d], cc_max, str(int(dx_range[cc_max_d])) + '[m], ' + str(cc_max), ha = 'left', va = 'bottom')
    ax_cc.hlines(0.7, xmin = -1000, xmax = 10, ls = '--', color = 'gray', zorder = 2)
    ax_cc.text(-1000, 0.7, r'$cc\,=\,0.7$', va = 'bottom', ha = 'left', fontsize=12)
    ax_cc.hlines(0.5, xmin = -1000, xmax = 10, ls = '--', color = 'gray', zorder = 2)
    ax_cc.text(-1000, 0.5, r'$cc\,=\,0.5$', va = 'bottom', ha = 'left', fontsize=12)

    cclist = []
    for j in range(len(InterpolatedXY[:,0])-1):
        if (cc[j, Ai] - 0.5) * (cc[j+1, Ai] - 0.5) <= 0:
            cclist.append(InterpolatedXY[j,0])
    ax_cc.axvspan(cclist[0]+10, cclist[-1], color = 'y', alpha = 0.3)
    ax_cc.axvspan(-90, -40, color = 'tomato', alpha = 0.3)
    ax_cc.text(cclist[0]+10, 0, r'$X\,=\,$' + str(int(cclist[0]+10)) , va = 'bottom', ha = 'right', rotation = 90, fontsize=10.5)
    ax_cc.text(cclist[1], 0,  r'$X\,=\,$' + str(int(cclist[1])), va = 'bottom', ha = 'right', rotation = 90, fontsize=10.5)
    ax_cc.text(-90, 0, r'$X\,=\,$' + '-90', va = 'bottom', ha = 'right', rotation = 90, fontsize=10.5)
    ax_cc.text(-40, 0, r'$X\,=\,$' + '-40', va = 'bottom', ha = 'right', rotation = 90, fontsize=10.5)

    ax_cc.set_xlim(-1000,10)
    ax_cc.set_ylim(0,1)
    ax_cc.set_xlabel(r'$X\,\rm{[m]}$')
    ax_cc.set_ylabel('Correlation coefficients')
    # ax_cc.grid(which='major',color='k',linestyle='--',linewidth = 0.4,alpha = 0.5)
    # ax_cc.grid(which='minor',color='k',linestyle='--',linewidth = 0.3,alpha = 0.5)
    ax_cc.grid()
    plt.tight_layout()

    fig_cc.savefig(savedir + '/' + 'cc_overview_' + str(round(np.rad2deg(Angle_i))) + '[deg].png', pad_inches=0.05)
    plt.close()

#%%
### 全ての座標系でccと回帰直線を求め、相関係数が基準値以上のXにおいて、風外乱0、左右それぞれからの風(風速1[m/s]程度？)でのYの値を分かりやすくtrajにプロット
## 表示モード切替
plot_SW = 0
# 0: プロットなし
# 1: プロットあり　一定の風速で、所定の座標系のY軸正、または負方向からの風が吹いている場合の基準航路をプロット
## cc基準値設定　将来的には、全ての方位角における最大値？変になる？
cc_lim = 0.7
# 風外乱ベクトル設定　空間的・時間的に一様な風外乱ベクトルのY方向成分の大きさを設定（右舷側からの風を正とする）
wind_v = 0 #-5.0 #[m/s]
# %% 原点からの距離ごとに最も相関が大きい座標系を検索し、プロットする
cc_max = np.zeros((len(cc), 3))
cc_max[:,0] = dx_range_base
for cci in range(len(cc_max)):
    for Ai in range(len(AngleCoord)):
        if abs(cc[cci, Ai]) > abs(cc_max[cci, 1]):
            cc_max[cci, 1] = cc[cci, Ai]
            cc_max[cci, 2] = AngleCoord[Ai]

## 全航路を一旦XY座標にプロット
fig = plt.figure(figsize=(4*1.414, 4*1.414), dpi=300, linewidth=0, edgecolor='w')
ax = fig.add_subplot(111)

for j in range(len(map_chip)):
    berth_EAST_LONGITUDE, berth_NORTH_LATITUDE = READ_LATLONG('mapdata/csv/' + map_chip[j] + '_LATLONG.csv')
    berth_latlon = np.empty((len(berth_EAST_LONGITUDE), 2))
    berth_latlon[:, 0] = berth_NORTH_LATITUDE
    berth_latlon[:, 1] = berth_EAST_LONGITUDE
    berth_latlon_df = pd.DataFrame(data = berth_latlon, columns= ['latitude', 'longitude'])
    berth_xy = convert_to_xy(berth_latlon_df, df_berth['Latitude'][0], df_berth['Longitude'][0], df_berth['Psi[deg]'][0])
    berth_xy = berth_xy.values

    ax.fill_betweenx(
        berth_xy[:,0],
        berth_xy[:,1],
        facecolor='gray',
        alpha=0.3
    )
    ax.plot(
        berth_xy[:,1],
        berth_xy[:,0],
        color = "k",
        linestyle ="-",
        lw = 0.5
    )

for file_i in tqdm.tqdm(range(len(files))):
    file_id = Path(files[file_i]).stem
    file_id = file_id.split('_')[0] + file_id.split('_')[1]
    date_id = datetime.datetime.strptime(file_id, '%Y%m%d%H%M')
    # input the day's data from csv
    TIME_SHERIES_DATA = INPUT_DATA2(files[file_i], ship_status.Lpp, ship_status.B)
    for i in range(len(TIME_SHERIES_DATA['TIME'][:])):
        if date_id == TIME_SHERIES_DATA['TIME'][i]:
            t0_i = i
            break
    TIME_RELATIVE = np.zeros(len(TIME_SHERIES_DATA['TIME']), dtype = 'int')
    for i in range(len(TIME_RELATIVE)):
        TIME_RELATIVE[i] = i - t0_i
    latlon = np.empty((len(TIME_SHERIES_DATA['MS_NORTH_LATITUDE_DECIMAL']), 2))
    latlon[:, 0] = TIME_SHERIES_DATA['MS_NORTH_LATITUDE_DECIMAL'][:]
    latlon[:, 1] = TIME_SHERIES_DATA['MS_EAST_LONGITUDE_DECIMAL'][:]
    latlon_df = pd.DataFrame(data = latlon, columns= ['latitude', 'longitude'])
    xy = convert_to_xy(latlon_df, df_berth['Latitude'][0], df_berth['Longitude'][0], df_berth['Psi[deg]'][0])

    xy = xy.values
    ax.plot(xy[:, 1], xy[:, 0], ls = '--', lw = 0.7, c = 'gray', alpha = 0.7)

## baseangleにおいて、ccと回帰曲線を求め、相関係数が基準値以上のXにおいて、風外乱0でのYの値をプロット
# dx_rpt, fit_rotのログ
dxLog  = []
fitLog = []
# 後で、全ての方位角で同様の操作を行う
LimRadius = 20 * ship_status.Lpp
rotatedX  = np.empty(2)
rotatedY  = np.empty(2)
xmin = -50; xmax = 50; ymin = -50; ymax = 50
for Ai in range(len(AngleCoord)):
    Angle_i = AngleCoord[Ai]
    cc_color = np.array([cm((Angle_i / 2 * np.pi)+0.5)])
    cc_color = 'tomato'
    rotatedX[0], rotatedY[0] = RotateAroundOriginal( LimRadius, 0, Angle_i)
    rotatedX[1], rotatedY[1] = RotateAroundOriginal(-LimRadius, 0, Angle_i)
    # ax.plot(rotatedY, rotatedX, ls = '--', color = cc_color, lw = 0.8, zorder = 1)

    for dx_i in range(len(InterpolatedXY[:, 0])):
        if plot_SW == 0:
            if abs(cc[dx_i, Ai]) >= cc_lim:
                dx_rot, fit_rot = RotateAroundOriginal(InterpolatedXY[dx_i,0], fit[dx_i, 1, Ai], Angle_i)
                # ax.plot(fit_rot, dx_rot, 'o', markersize=8, color = 'k', #'#FF4B00', 
                #         zorder = 3, alpha = 1)
                c = patches.Circle(xy=[fit_rot, dx_rot], radius=5.1899999999999995, fc='olive', ec='k', zorder = 3)
                ax.add_patch(c)
                xmin = min(fit_rot, xmin); xmax = max(fit_rot, xmax); ymin = min(dx_rot, ymin); ymax = max(dx_rot, ymax)
            elif 0.7 > abs(cc[dx_i, Ai]) >= 0.5:
                dx_rot, fit_rot = RotateAroundOriginal(InterpolatedXY[dx_i,0], fit[dx_i, 1, Ai], Angle_i)
                # ax.plot(fit_rot, dx_rot, '.', markersize=5, color = 'k', #'#FF4B00', 
                #         zorder = 2, alpha = 0.7)
                c = patches.Circle(xy=[fit_rot, dx_rot], radius=5.1899999999999995*2/3, fc='gray', ec='k', zorder = 2)
                ax.add_patch(c)
                if abs(wind_v)>=1e-6:
                    dx_rot, fit_rot = RotateAroundOriginal(InterpolatedXY[dx_i,0],  wind_v * fit[dx_i, 0, Ai] +  fit[dx_i, 1, Ai], Angle_i)
                    ax.plot(fit_rot, dx_rot, '.', markersize=10, color = cc_color, zorder = 2, alpha = 1.0)
                    dxLog.append(dx_rot)
                    fitLog.append(fit_rot)

                    xmin = min(fit_rot, xmin); xmax = max(fit_rot, xmax); ymin = min(dx_rot, ymin); ymax = max(dx_rot, ymax)

        elif plot_SW == 1:
            if Angle_i == cc_max[dx_i, 2] and abs(cc_max[dx_i, 1]) > cc_lim:
                dx_rot, fit_rot = RotateAroundOriginal(InterpolatedXY[dx_i,0], fit[dx_i, 1, Ai], Angle_i)
                cc_color = np.array([cm((cc_max[dx_i, 2] / 2 * np.pi)+0.5)])
                cc_color = 'tomato'
                ax.plot(fit_rot, dx_rot, '.', markersize=20, color = 'k',zorder = 2, alpha = 1)

                xmin = min(fit_rot, xmin); xmax = max(fit_rot, xmax); ymin = min(dx_rot, ymin); ymax = max(dx_rot, ymax)

                if abs(wind_v)>=1e-6:
                    dx_rot, fit_rot = RotateAroundOriginal(InterpolatedXY[dx_i,0],  wind_v * fit[dx_i, 0, Ai] +  fit[dx_i, 1, Ai], Angle_i)
                    ax.plot(fit_rot, dx_rot, '.', markersize=10, color = cc_color, zorder = 2, alpha = 1)
                    dxLog.append(dx_rot)
                    fitLog.append(fit_rot)

                    xmin = min(fit_rot, xmin); xmax = max(fit_rot, xmax); ymin = min(dx_rot, ymin); ymax = max(dx_rot, ymax)

    ### plot the parallel position
    # if Angle_i == 0.0:
    #     for i in range(len(ParallelXY)):
    #         ax.plot(ParallelXY[i,1], ParallelXY[i,0], '.', markersize=5, color = 'c', zorder = 2, alpha = 0.7)
    #     ax.plot(np.mean(ParallelXY[:,1]), np.mean(ParallelXY[:,0]), '.', markersize=20, color = 'b', zorder = 3, alpha = 1)
# 基準座標軸描画
# ax.vlines(x = 0, ymin = -LimRadius, ymax = LimRadius, lw = 1.5, ls = '-', color = 'k', zorder = 1)
# ax.hlines(y = 0, xmin = -LimRadius, xmax = LimRadius, lw = 1.5, ls = '-', color = 'k', zorder = 1)
# グラフ設定
ax.set_xlabel(r'$Y\,\rm{[m]}$')
ax.set_ylabel(r'$X\,\rm{[m]}$')
# ax.set_title(r'$W_{\rm{Y}}$' + ' = ' + str(wind_v) +r'$\,\rm{[m/s]}$')
# ax.hlines(y =  ship_status.Lpp /10,  xmin = -3000, xmax = 3000, lw = 1.0, ls = '--')
# ax.hlines(y = -ship_status.Lpp /10,  xmin = -3000, xmax = 3000, lw = 1.0, ls = '--')
ax.axhspan(-90,-40, color = 'tomato', alpha = 0.3)
ax.axhspan(cclist[0]+10, cclist[-1], color = 'y', alpha = 0.3)

ax.axis('scaled')

ax.xaxis.tick_top()
ax.yaxis.tick_right()
ax.spines["left"].set_color("none")      # グラフ右側の軸(枠)を消す
ax.spines["bottom"].set_color("none")        # グラフ上側の軸(枠)を消す
ax.spines['right'].set_position('zero')    #グラフ左側の軸(枠)が原点を通る
ax.spines['top'].set_position('zero') 

ax.set_xticks(np.arange(-800,xmax+1, 100))
labels = ax.set_xticklabels( [ ( x if x!=0 else '') for x in np.arange(-800,xmax+1,100)] )
# for t in labels :
#     t.set_path_effects([patheffects.Stroke(linewidth=3,foreground='white'),patheffects.Normal()])

ax.set_yticks(np.arange(-1000,ymax + 1,100))
labels = ax.set_yticklabels( [ ( y if y!=0 else '') for y in np.arange(-1000,ymax + 1,100)] )
# for t in labels :
#     t.set_path_effects([patheffects.Stroke(linewidth=3,foreground='white'),patheffects.Normal()])
ax.tick_params(which='major',direction='inout',length=5)

xmax = min(5 * ship_status.Lpp, xmax); ymax = min(5 * ship_status.Lpp, ymax)
xmin = max(-5 * ship_status.Lpp, xmin); ymin = max(-5 * ship_status.Lpp, ymin)
ymin, ymax = expand_lim(ymin, ymax, 1.1)
xmin, xmax = expand_lim(xmin, xmax, 1.1)
# ax.set_ylim(-600, 50) #else1
# ax.set_xlim(-50, 400)
# ax.set_ylim(-200, 50) #sakai 1B
# ax.set_xlim(-100, 20)
ax.set_ylim(-500, 50) #sakai 1A
ax.set_xlim(-400, 25)
# ax.set_ylim(-50, 400) #yokkaichi 1A
# ax.set_xlim(-20, 100)
# ax.set_ylim(ymin, ymax)
# ax.set_xlim(xmin, xmax)

colors = ["olive", "gray"]
texts = [r'$0.7\,\leq\,|cc|$', r'$0.5\,\leq\,|cc|\,<\,0.7$']
markersizes = [1.5,1]
patches = [ plt.plot([],[], marker="o", ms=markersizes[i], ls="", mec='k', color=colors[i],
            label="{:s}".format(texts[i]) )[0]  for i in range(len(texts)) ]
ax.legend(handles=patches, bbox_to_anchor=(0, 0.2), #framealpha = 0.7,
           loc='lower left' )

# ax.legend(bbox_to_anchor=(1, 0), loc='lower left', borderaxespad=1,)


# ax.grid(which='major',color='k',linestyle='--',linewidth = 0.4,alpha = 0.5)
# ax.grid(which='minor',color='k',linestyle='--',linewidth = 0.3,alpha = 0.5)
if abs(wind_v) <= 1e-6:
    WindConditionText = 'NoWind'
else:
    WindConditionText = str(wind_v)

plt.tight_layout()


fig.savefig(savedir + '/' + 'CP_' + WindConditionText + target_port.name + '.png', pad_inches=0.05)
print(savedir + '/' + 'CP_' + WindConditionText + target_port.name + '.png')
plt.close()

# チェックポイント条件を出力
CaseID   = 262
TextFilePath = 'real_traj/DXT/SimulationSettings/case' + str(CaseID) + '_CP.txt'
StatusCompornents = ['x[m]', 'u[m/s]', 'y[m]', 'vm[m/s]', 'psi[rad]', 'r[rad/s]']
n_CP = 2 # チェックポイントの数


# with open(TextFilePath, mode='w') as f:
#     f.write('--- Way Point setting ---' + '\n')
#     f.write('n_CP' + ',' + str(n_CP) + '\n')
#     # X
#     f.write(StatusCompornents[0] + ',' + str(dxLog[0])+ '\n')
#     f.write(StatusCompornents[0] + ',' + str(dxLog[-1])+ '\n')
#     # Y
#     f.write(StatusCompornents[2] + ',' + str(fitLog[0])+ '\n')
#     f.write(StatusCompornents[2] + ',' + str(fitLog[-1])+ '\n')
#     # d_CP
#     f.write('d_CP[m]' + ',' + str(ship_status.Lpp / 20)+ '\n')
#     # psi_tol
#     f.write('psi_tol[rad]' + ',' + str(np.pi)+ '\n')
#     # U_tol
#     f.write('U_tol[mps]' + ',' + str(2000.0 * 1852/3600)+ '\n')
#     # Parallel position
#     f.write('X_parallel[m]' + ',' + str(np.mean(ParallelXY[:,0]))+ '\n')
#     f.write('Y_parallel[m]' + ',' + str(np.mean(ParallelXY[:,1]))+ '\n')
#     f.write('psi_parallel[rad]' + ',' + str(np.deg2rad(np.mean(ParallelXY[:,2])))+ '\n')
#     # Wind Condition
#     f.write('--- Wind Condition setting ---' + '\n')
#     if abs(wind_v) <= 1e-6:
#         f.write('NoWind')
#     elif wind_v < 1e-6:
#         f.write('windd[rad]' + ',' + str(-np.pi/2)+ '\n')
#         f.write('windv[mps]' + ',' + str(abs(wind_v))+ '\n')
#     elif wind_v > 1e-6:
#         f.write('windd[rad]' + ',' + str(np.pi/2)+ '\n')
#         f.write('windv[mps]' + ',' + str(abs(wind_v))+ '\n')
#     else:
#         f.write('Error in wind condition')

# チェックポイントをcsvファイルに出力
CP_array = np.empty((len(InterpolatedXY[:,0]), 4))
CP_array[:,0] = InterpolatedXY[:,0]
CP_array[:,1] = fit[:, 0, 0]
CP_array[:,2] = fit[:, 1, 0]
CP_array[:,3] = cc[:,0]


df_CP = pd.DataFrame(data = CP_array, columns=['x[m]', 'A', 'B', 'cc'])
savedir = 'Output/CheckPoint'
os.makedirs(savedir, exist_ok = True)
df_CP.to_csv(savedir + '/GeneratedTraj_' + '0.0[rad]' + '.csv', index = None)












