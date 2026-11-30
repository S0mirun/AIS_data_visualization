### 航路最適化計算の際の各種条件を求めるプログラム　2023/3/1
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
import japanize_matplotlib
import matplotlib.cm as cm
import matplotlib.patches as patches
import seaborn as sns
import pickle
from scipy import interpolate


from Input import INPUT_DATA2, READ_LATLONG, GET_BERTHING_DATA, pickle_dump, pickle_load
from subroutine import overall, sakai_bay, yokkaichi_bay, Tokyo_bay, else_bay
from subroutine import convert_to_xy, map_chip, ship_status, latlon_parameter
from subroutine import INTERPOLATE, distance, speed_integral, SPEED_AVE_SD, cal_cc, RENEWXYLIM, expand_lim, GETFINAL, RotateAroundOriginal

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

### 初期設定
## 対象とする港を決定
target_port = sakai_bay.port1A
## 対象港の着桟データを抽出
dirname = 'real_traj/DXT/csv/'
files = glob.glob(dirname + target_port.name + '/*' + '.csv')

# 開始条件・終了条件
InitialX = np.zeros(6)
FinalX   = np.zeros(6)

#設定ファイル入力用テキストファイル
CaseID   = 204
TextFilePath = 'real_traj/DXT/SimulationSettings/case' + str(CaseID) + '.txt'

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

## 開始条件
# 最も平均風速が小さい航行記録において、経路長がおおよそ10Lpp程度となるような座標、方位角、速度成分を抽出する
print('Get the initial condition')
# 初期化
WindSpeedArray = np.empty(len(files))
# 平均風速が小さい航行記録を抽出する
for file_i in range(len(files)):
    TIME_SHERIES_DATA = INPUT_DATA2(files[file_i], ship_status.Lpp, ship_status.B)

    # 風速の平均値を計算する
    WindSpeedArray[file_i] = np.mean(abs(TIME_SHERIES_DATA['WIND_VELOCITY_MPS'][:]))

TargetFileId = np.argmin(WindSpeedArray)
print('The minimum average wind speed = ' + str(WindSpeedArray[TargetFileId]) + '[m/s]')

# 対象の航跡のデータを取得
TIME_SHERIES_DATA = INPUT_DATA2(files[TargetFileId], ship_status.Lpp, ship_status.B)

latlon = np.empty((len(TIME_SHERIES_DATA['MS_NORTH_LATITUDE_DECIMAL']), 2))
latlon[:, 0] = TIME_SHERIES_DATA['MS_NORTH_LATITUDE_DECIMAL'][:]
latlon[:, 1] = TIME_SHERIES_DATA['MS_EAST_LONGITUDE_DECIMAL'][:]
latlon_df = pd.DataFrame(data = latlon, columns= ['latitude', 'longitude'])
xy = convert_to_xy(latlon_df, df_berth['Latitude'][0], df_berth['Longitude'][0], df_berth['Psi[deg]'][0])
xy = xy.values

ErrorFromStandard = np.empty(len(xy))
Standard          = 10 * ship_status.Lpp
mode = 1 # 0: distance from end point, 1: path length
if mode == 0:
    Distance = np.empty(len(xy))
    for i in range(len(Distance)):
        Distance[i]          = (xy[i,0]**2 + xy[i,1]**2) **(1/2)
        ErrorFromStandard[i] = abs(Distance[i] - Standard)
elif mode == 1:
    PathLength = speed_integral(TIME_SHERIES_DATA['SHIP_SPEED_GPS'][:], 60)
    ErrorFromStandard[:] = abs(PathLength[:] - Standard)

TargetXY = xy[np.argmin(ErrorFromStandard), :]

print('Target X = ' + str(TargetXY[0]) + '[m]')
print('Target Y = ' + str(TargetXY[1]) + '[m]')

print('Distance from original point = ' + str(((TargetXY[0] ** 2) + (TargetXY[1] ** 2))**(1/2)) + '[m]')

# 対象の座標位置での相対方位角を取得
Psi = np.empty(len(TIME_SHERIES_DATA['HEAD_ANGLE_GYRO'][:]))
Psi[:] = np.rad2deg(np.arctan2(
    np.sin(np.deg2rad(TIME_SHERIES_DATA['HEAD_ANGLE_GYRO'][:] - df_berth['Psi[deg]'][0])),
    np.cos(np.deg2rad(TIME_SHERIES_DATA['HEAD_ANGLE_GYRO'][:] - df_berth['Psi[deg]'][0]))
    ))
TargetPsi = Psi[np.argmin(ErrorFromStandard)]

# 対象の座標位置での船速を取得
TargetU = TIME_SHERIES_DATA['SHIP_SPEED_GPS'][np.argmin(ErrorFromStandard)] * 1852 / 3600
print('Target U = ' + str(TargetU * 3600/1852) + '[knot]')
print('Target U = ' + str(TargetU) + '[m/s]')
print('make the process to output the initial condition ')

# 得られた初期条件を配列に代入
InitialX[0] = TargetXY[0] # x
InitialX[1] = TargetU # u
InitialX[2] = TargetXY[1] # y
InitialX[3] = 0.0 # vm
InitialX[4] = np.deg2rad(TargetPsi) # psi
InitialX[5] = 0.0 # r

## 終了条件
# 全てゼロの場合
# FinalX[:] = 0.0
# 指定した時点での状態量を用いる場合
# 10:57を用いる
TargetId = -11 #現時点では、動画を見ながら手作業で確認する必要あり
TargetXY  = xy[TargetId, :]
TargetPsi = Psi[TargetId]

# 得られた初期条件を配列に代入
FinalX[0] = TargetXY[0] # x
FinalX[1] = 0.0 # u
FinalX[2] = TargetXY[1] # y
FinalX[3] = 0.0 # vm
FinalX[4] = np.deg2rad(TargetPsi) # psi
FinalX[5] = 0.0 # r


# 風外乱条件
# 無風
WindV = 0.0
WindD = 0.0
# 左舷側→右舷側の定常風
WindV = 5.0
WindD = -90.0
# 右舷側→左舷側の定常風
# WindV = 5.0
# WindD = 90.0
#対象航跡の平均風外乱
# WindV = np.mean(abs(TIME_SHERIES_DATA['WIND_VELOCITY_MPS'][:]))
# WindD = ...

## 地形
# 大きく、閉じた領域である必要がある
# 国土地理院地図上で簡易地形を得る
# 詳細描画時との差を比較する
fig = plt.figure(figsize=(9, 9), dpi=100, linewidth=0, edgecolor='w')
ax = fig.add_subplot(111)

# 詳細描画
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
        facecolor='b', 
        alpha=0.3
    )
    ax.plot(
        berth_xy[:,1],
        berth_xy[:,0],
        color = "k",
        linestyle ="-",
        lw = 0.5
    )
# 簡易描画
berth_EAST_LONGITUDE_TARGET, berth_NORTH_LATITUDE_TARGET = READ_LATLONG('mapdata/csv/simulation_sakai1.csv')
berth_latlon_target = np.empty((len(berth_EAST_LONGITUDE_TARGET), 2))
berth_latlon_target[:, 0] = berth_NORTH_LATITUDE_TARGET
berth_latlon_target[:, 1] = berth_EAST_LONGITUDE_TARGET
berth_latlon_df_target = pd.DataFrame(data = berth_latlon_target, columns= ['latitude', 'longitude'])
berth_xy_target = convert_to_xy(berth_latlon_df_target, df_berth['Latitude'][0], df_berth['Longitude'][0], df_berth['Psi[deg]'][0])
berth_xy_target = berth_xy_target.values

ax.fill_betweenx(
    berth_xy_target[:,0], 
    berth_xy_target[:,1],
    facecolor='g', 
    alpha=0.5
)
ax.plot(
    berth_xy_target[:,1],
    berth_xy_target[:,0],
    color = "k",
    linestyle ="-",
    lw = 0.7
)

# plot the initial and final position of the target ship
ax.plot(InitialX[2], InitialX[0], '.', color = 'b', markersize = 20)
ax.plot(FinalX[2]  , FinalX[0]  , '.', color = 'r', markersize = 20)

ax.set_xlabel(r'$Y\,\rm{[m]}$')
ax.set_ylabel(r'$X\,\rm{[m]}$')

ymin, ymax = expand_lim(
    min(InitialX[0], FinalX[0], np.amin(berth_xy_target[:,0])),
    max(InitialX[0], FinalX[0], np.amax(berth_xy_target[:,0])),
    1.2)
xmin, xmax = expand_lim(
    min(InitialX[2], FinalX[2], np.amin(berth_xy_target[:,1])),
    max(InitialX[2], FinalX[2], np.amax(berth_xy_target[:,1])),
    1.2)

ax.axis('scaled')

ax.grid(which='major',color='k',linestyle='--',linewidth = 0.4,alpha = 0.5)
ax.grid(which='minor',color='k',linestyle='--',linewidth = 0.3,alpha = 0.5)

ax.set_xlim(xmin, xmax)
ax.set_ylim(ymin, ymax)

plt.tight_layout()
fig.savefig('test/test_map/check_plot_berth.png', pad_inches=0.05)
plt.close()

#設定ファイル入力用テキストファイルへの出力
# 設定
StatusCompornents = ['x[m]', 'u[m/s]', 'y[m]', 'vm[m/s]', 'psi[rad]', 'r[rad/s]']
WindCompornents   = ['Vw[m/s]', 'Dw[rad]']
BerthCompornents  = ['x[m]', 'y[m]']
with open(TextFilePath, mode='w') as f:

    # initial condition
    f.write('--- initial condition ---' + '\n')
    for i in range(len(StatusCompornents)):
        f.write(StatusCompornents[i] + ',' + str(InitialX[i])+ '\n')
    # final condition
    f.write('--- final condition ---' + '\n')
    for i in range(len(StatusCompornents)):
        f.write(StatusCompornents[i] + ',' + str(FinalX[i])+ '\n')
    # wind condition
    f.write('--- wind condition ---' + '\n')
    f.write(WindCompornents[0] + ',' + str(WindV)+ '\n')
    f.write(WindCompornents[1] + ',' + str(np.deg2rad(WindD))+ '\n')
    # berth condition
    f.write('--- berth condition ---' + '\n')
    f.write('points of berth' + ',' + str(len(berth_xy_target))+ '\n')
    for i in range(len(berth_xy_target)-1):
        f.write(str(berth_xy_target[i, 0]) +  ',' + str(berth_xy_target[i, 1]) + '\n')

