### This program will classify the ports and get their LatLong, the number of berthing data from df_rest_all outputted by DXT.py

#%%
##import libraries and the subroutines
import sys as _sys, os as _os
_sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
from config import ship_status, OUT_DIR, CACHE_DIR, CSV_DIR, COORD_PORT_DIR, POST_DIR, LEGACY_DIR

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import math

from input_data import pickle_load
from ports import *
from analysis_utils import latlon_parameter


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
df_rest_all  = pickle_load(CACHE_DIR + '/df_rest_all.pickle')
print('rest points: ' + str(len(df_rest_all)))


def ports_in_bay(bay):
    return [v for v in vars(bay).values() if isinstance(v, type) and getattr(v, 'type', '') in ('area', 'port')]


#%%
### judge the areas of restpoint
## initialize
MainPortList = [bay for bay in BAY_LIST if len(bay.port_list) > 0]
for BayName in MainPortList:
    for PortName in BayName.port_list:
        PortName.DateIdList = []

columns_list = ['date', 'Latitude', 'Longitude', 'time[min]', 'Psi[rad]']
else_index = []
## main loop
for i in range(len(df_rest_all)):
    break_SW = 0 # 0: through, 1: break
    for BayName in MainPortList:
        if break_SW == 1:
            break
        for PortName in BayName.port_list:
            if PortName.minY_lat <= df_rest_all.iloc[i,1] <= PortName.maxY_lat and PortName.minY_long <= df_rest_all.iloc[i,2] <= PortName.maxY_long:
                PortName.DateIdList.append(i)
                break_SW = 1
                break
    if break_SW == 0:
        else_index.append(i)
df_rest_else = df_rest_all.iloc[else_index].reset_index(drop = True)
#%%
print('rest points not in main ports: ' + str(len(df_rest_else)))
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
### classification of main ports
columns_list_port = ['portID', 'name', 'minLat[deg]', 'maxLat[deg]', 'minLong[deg]', 'maxLong[deg]']
PortIDBase = {bay.name: 1000 * (k + 1) for k, bay in enumerate(BAY_LIST)}
for bay in BAY_LIST:
    FocusedPort = ports_in_bay(bay)
    if len(FocusedPort) == 0:
        continue
    df_port = pd.DataFrame([[
        PortIDBase[bay.name] + i,
        FocusedPort[i].name,
        FocusedPort[i].minY_lat,
        FocusedPort[i].maxY_lat,
        FocusedPort[i].minY_long,
        FocusedPort[i].maxY_long] for i in range(len(FocusedPort))],
        columns = columns_list_port)
    df_port.to_csv(COORD_PORT_DIR + '/' + bay.name + '.csv', index = None)

#%%
## get the each point's LatLong
columns_list_total = ['portID', 'Num', 'Latmean[deg]', 'Longmean[deg]', 'group']
rows = []
# case of main ports
for BayName in MainPortList:
    IDBase = PortIDBase[BayName.name]
    for PortIndex, PortName in enumerate(BayName.port_list):
        lat  = [df_rest_all.iloc[DateId,1] for DateId in PortName.DateIdList]
        long = [df_rest_all.iloc[DateId,2] for DateId in PortName.DateIdList]
        rows.append([IDBase + PortIndex, len(PortName.DateIdList),
                     np.mean(lat) if lat else np.nan, np.mean(long) if long else np.nan, BayName.name])
# case of else ports
for PortIndex, PortKey in enumerate(PortList):
    lat  = [df_rest_else.iloc[DateId,1] for DateId in PortList[PortKey]]
    long = [df_rest_else.iloc[DateId,2] for DateId in PortList[PortKey]]
    rows.append([PortIndex, len(PortList[PortKey]), np.mean(lat), np.mean(long), 'Else'])
df_total = pd.DataFrame(rows, columns = columns_list_total)
# sort the dataframe by portID
df_total = df_total.sort_values('portID', ascending = True).reset_index(drop = True)
df_total.to_csv(OUT_DIR + '/port_classify_total.csv', index = None)
print('ports: ' + str(len(df_total)))



#%%
## show the number of each point in graph
df_plot = df_total[df_total['Num'] > 0]
if len(df_plot) == 0:
    print('no rest point in any port')
else:
    Nmax = int(df_plot['Num'].max())
    NumList = np.arange(1, Nmax + 1)
    groups = [bay.name for bay in MainPortList if bay.name in set(df_plot['group'])] + (['Else'] if 'Else' in set(df_plot['group']) else [])
    CountList = {g: np.zeros(len(NumList), dtype = int) for g in groups}
    for i in range(len(df_plot)):
        CountList[df_plot.iloc[i]['group']][int(df_plot.iloc[i]['Num']) - 1] += 1

    #%%
    # plot the bar graph
    fig, ax = plt.subplots(figsize=(9,6), dpi=160)
    fig.patch.set_facecolor('white')
    colors = plt.get_cmap('tab20')
    bottom = np.zeros(len(NumList), dtype = int)
    for k, g in enumerate(groups):
        ax.bar(NumList, CountList[g], bottom = bottom, width = 1, edgecolor = 'black', linewidth = 0.5,
               color = 'tab:gray' if g == 'Else' else colors(k % 20), label = g)
        bottom = bottom + CountList[g]
    ax.legend(bbox_to_anchor=(1.02, 1), loc='upper left', borderaxespad=0, fontsize = 10)
    ax.grid(axis='y', linestyle='dotted', color='k')
    ax.set_xlim(0.5, Nmax + 0.5)
    ax.set_xlabel('Frequency of rest[time(s)]')
    ax.set_ylabel('Number of berth(s)')
    plt.tight_layout()
    plt.savefig(OUT_DIR + '/Berth_Num-RestFreq.png', pad_inches = 0.05)
    plt.close()

#%%
FreqStandard = 12
print('ports with rest >= ' + str(FreqStandard) + ' times: ' + str(int((df_total['Num'] >= FreqStandard).sum())))
