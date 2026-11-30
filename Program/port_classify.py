### This program will classify the ports and get their LatLong, the number of berthing data from df_rest_all outputted by DXT.py

#%%
##import libraries and the subroutines
import numpy as np
import pandas as pd
import matplotlib as mpl
import shutil
import os
import glob
import tqdm
from pathlib import Path
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.path import Path
from matplotlib import gridspec
import math
import datetime
import matplotlib.cm as cm
import matplotlib.patches as patches

import pickle

from Input import INPUT_DATA, READ_LATLONG, INFO_AROUND_OS, pickle_dump, pickle_load
from subroutine import overall, sakai_bay, yokkaichi_bay, Tokyo_bay, map_chip, OS_list, ship_status, CONNECT, JUDGE_OS, latlon_parameter


#%%
plt.rcParams['font.family']       = 'Times New Roman'
plt.rcParams['xtick.direction']   = 'in'
plt.rcParams['ytick.direction']   = 'in'
plt.rcParams['xtick.major.width'] = 1.0
plt.rcParams['ytick.major.width'] = 1.0
plt.rcParams['mathtext.fontset']  = 'stix'
plt.rcParams['font.size']         = 15
plt.rcParams['axes.linewidth']    = 1.0
plt.rcParams["legend.framealpha"] = 1.0
#%%
## subroutine to calculate the distance[m] from differance of LatLong
def DistanceFromLatLong(lat1, long1, lat2, long2):
    a_rad_lat = math.radians(lat1)
    a_rad_lon = math.radians(long1)
    b_rad_lat = math.radians(lat2)
    b_rad_lon = math.radians(long2)
    m_lat = (a_rad_lat + b_rad_lat) / 2 # 平均緯度
    d_lat = a_rad_lat - b_rad_lat # 緯度差
    d_lon = a_rad_lon - b_rad_lon # 経度差
    W = math.sqrt(1-latlon_parameter.E2*math.pow(math.sin(m_lat),2))
    M = latlon_parameter.EQUATOR_RADIUS*(1-latlon_parameter.E2) / math.pow(W, 3) # 子午線曲率半径
    N = latlon_parameter.EQUATOR_RADIUS / W # 卯酉線曲率半径
    # d = math.sqrt(math.pow(M*d_lat,2) + math.pow(N*d_lon*math.cos(m_lat),2) + math.pow(point_a.altitude-point_b.altitude,2))
    d = math.sqrt(math.pow(M*d_lat,2) + math.pow(N*d_lon*math.cos(m_lat),2))
    return d

#%%
## input df_rest_all from pickle file
df_rest_all  = pickle_load('./optoutput/df_rest_all.pickle')
print(df_rest_all)

#%%
### judge the areas of restpoint
## initialize
MainPortList = [sakai_bay, yokkaichi_bay, Tokyo_bay]
for BayName in MainPortList:
    for PortName in BayName.port_list:
        PortName.DateIdList = []

columns_list = ['date', 'Latitude', 'Longitude', 'time[min]', 'Psi[rad]']
df_rest_else = pd.DataFrame(columns = columns_list, index = None)
## main loop
for i in range(len(df_rest_all)):
    # check that the point is in the main bays(Osaka, Yokkaichi, Tokyo)
    # if it's in main port, the classification will be manual work
    break_SW = 0 # 0: through, 1: break
    for BayName in MainPortList:
        if break_SW == 1:
            break
        for PortName in BayName.port_list:
            if PortName.minY_lat <= df_rest_all.iloc[i,1] <= PortName.maxY_lat and PortName.minY_long <= df_rest_all.iloc[i,2] <= PortName.maxY_long:
                PortName.DateIdList.append(i)
                break_SW = 1
                break
    if break_SW == 1:
        pass
    else:
        df_rest = pd.DataFrame([
        df_rest_all.iloc[i,:]],
        columns = columns_list,index = None
        )
        df_rest_else = pd.concat([df_rest_else, df_rest])
#%%
print(df_rest_else)
for BayName in MainPortList:
    for PortName in BayName.port_list:
        print(PortName.name + ', ' +  str(len(PortName.DateIdList)))
#%%
## define the port area of the restpoints not in main port with standard distance
StandardDistance = 100 #[m]
Distance = np.empty((df_rest_else.shape[0], df_rest_else.shape[0]))
# calculate the distance between each restpoint
for i in range(df_rest_else.shape[0]):
    for j in range(df_rest_else.shape[0]):
        Distance[i, j] = DistanceFromLatLong(df_rest_else.iloc[i,1], df_rest_else.iloc[i,2], df_rest_else.iloc[j,1], df_rest_else.iloc[j,2])

#%%
# check the distance with standard distance and classify them to each list
count  = 0
ListId = 0
PortList = {}
for i in range(Distance.shape[0]):
    new = 0
    tmp = []
    tmp.append(i)
    for j in range(Distance.shape[0]):
        if Distance[i,j] <= StandardDistance:
            tmp.append(j)
            tmp = list(set(tmp))
            tmp.sort()
            print(i,j)
            count += 1
    for PortKey in PortList:
        SmallList = PortList[PortKey]
        for id in tmp:
            if id in SmallList:
                SmallList.extend(tmp)
                SmallList = list(set(SmallList))
                SmallList.sort()
                PortList[PortKey] = SmallList
                new = 1
    if new == 0:
        keyname = 'port_' + str(ListId)
        PortList[keyname] = tmp
        ListId += 1
        
        

print('total = ' + str(int(count/2)))


#%%
### classification of  Main ports
## set the port number as follows: Sakai:1XXX, Yokkaichi:2XXX, Tokyo:3XXX
columns_list_port = ['portID', 'minLat[deg]', 'maxLat[deg]', 'minLong[deg]', 'maxLong[deg]']
PortIDBase = {'Sakai':1000, 'Yokkaichi':2000, 'Tokyo': 3000}
#%% focus on Sakai bay
# make csv file to log the each port's LatLong
FocusedPort = [
    sakai_bay.port1A,
    sakai_bay.port1B,
    sakai_bay.port1C,
    sakai_bay.port2,
    sakai_bay.port3A,
    sakai_bay.port3B,
    sakai_bay.port3C,
]
df_Sakai = pd.DataFrame(columns = columns_list_port, index = None)
for i in range(len(FocusedPort)):
    df = pd.DataFrame([[
        PortIDBase['Sakai'] + i,
        FocusedPort[i].minY_lat,
        FocusedPort[i].maxY_lat,
        FocusedPort[i].minY_long,
        FocusedPort[i].maxY_long]],
        columns = columns_list_port, index =None
        )
    df_Sakai = pd.concat([df_Sakai, df])
# print(df_Sakai)
df_Sakai.to_csv('real_traj/DXT/coordinates_of_port/Sakai.csv', index = None)

#%% focus on Yokkaichi bay
# make csv file to log the each port's LatLong
FocusedPort = [
    yokkaichi_bay.port1A,
    yokkaichi_bay.port1B,
    yokkaichi_bay.port1C,
    yokkaichi_bay.port1D,
    yokkaichi_bay.port1E,
    yokkaichi_bay.port2A,
    yokkaichi_bay.port2B,
    yokkaichi_bay.port2C,
]
df_Yokkaichi = pd.DataFrame(columns = columns_list_port, index = None)
for i in range(len(FocusedPort)):
    df = pd.DataFrame([[
        PortIDBase['Yokkaichi'] + i,
        FocusedPort[i].minY_lat,
        FocusedPort[i].maxY_lat,
        FocusedPort[i].minY_long,
        FocusedPort[i].maxY_long]],
        columns = columns_list_port, index =None
        )
    df_Yokkaichi = pd.concat([df_Yokkaichi, df])
# print(df_Yokkaichi)
df_Yokkaichi.to_csv('real_traj/DXT/coordinates_of_port/Yokkaichi.csv', index = None)

#%% focus on Tokyo bay
# make csv file to log the each port's LatLong
FocusedPort = [
    Tokyo_bay.port1A,
    Tokyo_bay.port1B,
    Tokyo_bay.port1C,
    Tokyo_bay.port1D,
    Tokyo_bay.port1E,
    Tokyo_bay.port1F,
    Tokyo_bay.port2A,
    Tokyo_bay.port2B,
    Tokyo_bay.port2C,
    Tokyo_bay.port2D,
]
df_Tokyo = pd.DataFrame(columns = columns_list_port, index = None)
for i in range(len(FocusedPort)):
    df = pd.DataFrame([[
        PortIDBase['Tokyo'] + i,
        FocusedPort[i].minY_lat,
        FocusedPort[i].maxY_lat,
        FocusedPort[i].minY_long,
        FocusedPort[i].maxY_long]],
        columns = columns_list_port, index =None
        )
    df_Tokyo = pd.concat([df_Tokyo, df])
# print(df_Tokyo)
df_Tokyo.to_csv('real_traj/DXT/coordinates_of_port/Tokyo.csv', index = None)

#%%
## get the each point's LatLong
columns_list_total = ['portID', 'Num', 'Latmean[deg]', 'Longmean[deg]']
df_total = pd.DataFrame(columns = columns_list_total, index = None)

# case of main ports
for BayName in MainPortList:
    if BayName == sakai_bay:
        IDBase = PortIDBase['Sakai']
    elif BayName == yokkaichi_bay:
        IDBase = PortIDBase['Yokkaichi']
    elif BayName ==Tokyo_bay:
        IDBase = PortIDBase['Tokyo']
    else:
        IDBase = 0
    PortIndex = 0
    for PortName in BayName.port_list:
        lat  = []
        long = []
        for DateId in PortName.DateIdList:
            lat.append(df_rest_all.iloc[DateId,1])
            long.append(df_rest_all.iloc[DateId,2])
        df = pd.DataFrame([[
        IDBase + PortIndex,
        len(PortName.DateIdList),
        np.mean(lat),
        np.mean(long),]],
        columns = columns_list_total, index = None
        )
        df_total = pd.concat([df_total, df])
        PortIndex += 1

# case of else ports
PortIndex = 0
for PortKey in PortList:
    lat  = []
    long = []
    for DateId in PortList[PortKey]:
        lat.append(df_rest_else.iloc[DateId,1])
        long.append(df_rest_else.iloc[DateId,2])
    df = pd.DataFrame([[
    PortIndex,
    len(PortList[PortKey]),
    np.mean(lat),
    np.mean(long),]],
    columns = columns_list_total, index = None
    )
    df_total = pd.concat([df_total, df])
    PortIndex += 1
# sott the dataframe by portID
df_total = df_total.sort_values('portID', ascending = True)
print(df_total)



#%%
## show the number of each point in graph
# classify the ports by its number of rest point
Nmax = np.amax(df_total.iloc[:,1].values) + 1
NumList = np.arange(1,int(Nmax))
CountList = {
    'Sakai'    :np.zeros(len(NumList), dtype = int),
    'Yokkaichi':np.zeros(len(NumList), dtype = int),
    'Tokyo'    :np.zeros(len(NumList), dtype = int),
    'Else'     :np.zeros(len(NumList), dtype = int)
}

#%%
for i in range(len(df_total)):
    if 1000 <= df_total.iloc[i,0] < 2000:
        Key = 'Sakai'
    elif 2000 <= df_total.iloc[i,0] < 3000:
        Key = 'Yokkaichi'
    elif 3000 <= df_total.iloc[i,0] < 4000:
        Key = 'Tokyo'
    else:
        Key = 'Else'
    # print(df_total.iloc[i,1])
    CountList[Key][df_total.iloc[i,1]-1] += 1


#%%
# plot the bar graph
left            = NumList
heightSakai     = CountList['Sakai']
heightYokkaichi = CountList['Yokkaichi']
heightTokyo     = CountList['Tokyo']
heightElse      = CountList['Else']

# サブプロット2行1列のサブプロットを用意
fig, ax = plt.subplots(nrows=2, figsize=(9,6), dpi=160, sharex='col',
                       gridspec_kw={'height_ratios': (1,2)} )

fig.patch.set_facecolor('white') # 背景色を「白」に設定

# サブプロット間の上下間隔をゼロに設定
fig.subplots_adjust(hspace=0.0)

# 下段サブプロット
ax[1].set_ylim(0,21)  # 区間幅 400
ax[1].set_yticks(np.arange(0,21,2))

# 上段サブプロット
ax[0].set_ylim(200,220)  # 区間幅 200
ax[0].set_yticks(np.arange(210,221,10))

# 下段のプロット領域上辺を非表示
ax[1].spines['top'].set_visible(False)

# 上段のプロット領域底辺を非表示、X軸の目盛とラベルを非表示
ax[0].spines['bottom'].set_visible(False)
ax[0].tick_params(axis='x', which='both', bottom=False, labelbottom=False) 

d1 = 0.007 # X軸のはみだし量
d2 = 0.03 # ニョロ波の高さ
wn = 35   # ニョロ波の数（奇数値を指定）

pp = (0,d2,0,-d2)
px = np.linspace(-d1,1+d1,wn)
py = np.array([1+pp[i%4] for i in range(0,wn)])
p = Path(list(zip(px,py)), [Path.MOVETO]+[Path.CURVE3]*(wn-1))

line1 = mpatches.PathPatch(p, lw=4, edgecolor='black',
                          facecolor='None', clip_on=False,
                          transform=ax[1].transAxes, zorder=10)

line2 = mpatches.PathPatch(p,lw=3, edgecolor='white',
                           facecolor='None', clip_on=False,
                           transform=ax[1].transAxes, zorder=10,
                           capstyle='round')

a = ax[1].add_patch(line1)
a = ax[1].add_patch(line2)

kwargs = {'width':1,'edgecolor':"black",'linewidth':0.5}

ax[1].bar(left,CountList['Sakai'],                                                                                **kwargs, color = 'tab:blue'  , label = 'Sakai') # 下段
ax[1].bar(left,CountList['Yokkaichi'], bottom = CountList['Sakai'],                                               **kwargs, color = 'tab:orange', label = 'Yokkaichi') # 下段
ax[1].bar(left,CountList['Tokyo'],     bottom = CountList['Yokkaichi'] + CountList['Sakai'],                      **kwargs, color = 'tab:green' , label = 'Tokyo') # 下段
ax[1].bar(left,CountList['Else'],      bottom = CountList['Tokyo'] + CountList['Yokkaichi'] + CountList['Sakai'], **kwargs, color = 'tab:gray'  , label = 'Else') # 下段
ax[0].bar(left,CountList['Sakai'],                                                                                **kwargs, color = 'tab:blue'  ) # 上段
ax[0].bar(left,CountList['Yokkaichi'], bottom = CountList['Sakai'],                                               **kwargs, color = 'tab:orange') # 上段
ax[0].bar(left,CountList['Tokyo'],     bottom = CountList['Yokkaichi'] + CountList['Sakai'],                      **kwargs, color = 'tab:green' ) # 上段
ax[0].bar(left,CountList['Else'],      bottom = CountList['Tokyo'] + CountList['Yokkaichi'] + CountList['Sakai'], **kwargs, color = 'tab:gray'  ) # 上段

ax[1].legend(bbox_to_anchor=(1, 1), loc='upper right', borderaxespad=1)

ax[1].grid(axis='y',linestyle='dotted', color='k')
ax[0].grid(axis='y',linestyle='dotted', color='k')

ax[1].set_xticks(NumList)

ax[0].set_xlim(0.5, max(left)+0.5)
ax[1].set_xlim(0.5, max(left)+0.5)

ax[1].vlines(x = 11.5, ymin = 0, ymax = 11, ls = '--', color = 'r')

ax[1].set_xlabel('Frequency of rest[time(s)]')
ax[1].set_ylabel('')
fig.text(0.065, 0.35, 'Number of berth(s)', rotation=90)

plt.savefig('real_traj/DXT/Berth_Num-RestFreq.png', pad_inches = 0.05)
plt.show()

#%%
## show LatLong in map and aerial photograph
# get LatLong from df_total
FreqStandard = 12
for i in range(len(df_total)):
    if df_total.iloc[i,1] >= FreqStandard:
        print(df_total.iloc[i,:])
# plot overview( add the else port's class that meets the FreqStandard to subroutine.py)
# plot the LatLong in aerial photograph
# %%
