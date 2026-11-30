### The common functions and classes are saved in this file

import pandas as pd
import coord_conv
import numpy as np
import math
import matplotlib.pyplot as plt
import os
import tqdm
from pathlib import Path
import datetime
from scipy.optimize import curve_fit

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

# class of port and bay
class overall:
    gridspace = 0
    minY_lat = 20.2
    maxY_lat = 45.4
    minY_long = 135.0
    maxY_long = 122.5
    name = '_all'
    type = 'all'
class sakai_bay:
    gridspace = 1
    minY_lat = 34.3
    maxY_lat = 34.8
    minY_long = 135.0
    maxY_long = 135.5
    name = '_Osaka'
    type = 'bay'
    class port1:
        gridspace = 2
        minY_lat = 34.565
        maxY_lat = 34.610
        minY_long = 135.380
        maxY_long = 135.430
        name = '_Osaka_port1'
        showname = 'port1'
        type = 'port'
    class port1ABC:
        gridspace = 3
        minY_lat = 34.574
        maxY_lat = 34.577
        minY_long = 135.425
        maxY_long = 135.430
        name = '_Osaka_port1ABC'
        showname = 'port1ABC'
        type = 'port'
    class port1A:
        gridspace = 4
        minY_lat = 34.5763
        maxY_lat = 34.5768
        minY_long = 135.4275
        maxY_long = 135.4280
        name = '_Osaka_port1A'
        showname = 'port1A'
        type = 'port'
    class port1B:
        gridspace = 4
        minY_lat = 34.5757
        maxY_lat = 34.5762
        minY_long = 135.4272
        maxY_long = 135.4280
        name = '_Osaka_port1B'
        showname = 'port1B'
        type = 'port'
    class port1C:
        gridspace = 4
        minY_lat = 34.5742
        maxY_lat = 34.5748
        minY_long = 135.4277
        maxY_long = 135.4282
        name = '_Osaka_port1C'
        showname = 'port1C'
        type = 'port'
    class port2:
        gridspace = 2
        minY_lat = 34.650
        maxY_lat = 34.690
        minY_long = 135.170
        maxY_long = 135.210
        name = '_Osaka_port2'
        showname = 'port2'
        type = 'port'
    class port3:
        gridspace = 2
        minY_lat = 34.380
        maxY_lat = 34.430
        minY_long = 135.200
        maxY_long = 135.250
        name = '_Osaka_port3'
        showname = 'port3'
        type = 'port'
    class port3ABC:
        gridspace = 3
        minY_lat = 34.415
        maxY_lat = 34.422
        minY_long = 135.235
        maxY_long = 135.241
        name = '_Osaka_port3ABC'
        showname = 'port3ABC'
        type = 'port'    
    class port3A:
        gridspace = 4
        minY_lat = 34.4192
        maxY_lat = 34.4200
        minY_long = 135.2393
        maxY_long = 135.2398
        name = '_Osaka_port3A'
        showname = 'port3A'
        type = 'port'
    class port3B:
        gridspace = 4
        minY_lat = 34.4185
        maxY_lat = 34.4190
        minY_long = 135.2380
        maxY_long = 135.2386
        name = '_Osaka_port3B'
        showname = 'port3B'
        type = 'port'
    class port3C:
        gridspace = 4
        minY_lat = 34.4178
        maxY_lat = 34.4182
        minY_long = 135.2370
        maxY_long = 135.2375
        name = '_Osaka_port3C'
        showname = 'port3C'
        type = 'port'
    port_list = [port1, port2, port3]
class yokkaichi_bay:
    gridspace = 1
    minY_lat = 34.9
    maxY_lat = 35.0
    minY_long = 136.63
    maxY_long = 136.75
    name = '_Yokkaichi'
    type = 'bay'
    class port1:
        gridspace = 2
        minY_lat = 34.950
        maxY_lat = 34.975
        minY_long = 136.635
        maxY_long = 136.665
        name = '_Yokkaichi_port1'
        showname = 'port1'
        type = 'port'
    class port1A:
        gridspace = 4
        minY_lat = 34.9714
        maxY_lat = 34.9722
        minY_long = 136.650
        maxY_long = 136.651
        name = '_Yokkaichi_port1A'
        showname = 'port1A'
        type = 'port'
    class port1B:
        gridspace = 4
        minY_lat = 34.969
        maxY_lat = 34.9700
        minY_long = 136.649
        maxY_long = 136.650
        name = '_Yokkaichi_port1B'
        showname = 'port1B'
        type = 'port'
    class port1C:
        gridspace = 4
        minY_lat = 34.965
        maxY_lat = 34.9658
        minY_long = 136.648
        maxY_long = 136.6485
        name = '_Yokkaichi_port1C'
        showname = 'port1C'
        type = 'port'
    class port1D:
        gridspace = 4
        minY_lat = 34.960
        maxY_lat = 34.9615
        minY_long = 136.646
        maxY_long = 136.648
        name = '_Yokkaichi_port1D'
        showname = 'port1D'
        type = 'port'    
    class port1E:
        gridspace = 4
        minY_lat = 34.959
        maxY_lat = 34.960
        minY_long = 136.6455
        maxY_long = 136.6475
        name = '_Yokkaichi_port1E'
        showname = 'port1E'
        type = 'port'
    class port2:
        gridspace = 2
        minY_lat = 34.935
        maxY_lat = 34.952
        minY_long = 136.635
        maxY_long = 136.655
        name = '_Yokkaichi_port2'
        showname = 'port2'
        type = 'port'
    class port2A:
        gridspace = 4
        minY_lat = 34.9445
        maxY_lat = 34.9452
        minY_long = 136.641
        maxY_long = 136.6418
        name = '_Yokkaichi_port2A'
        showname = 'port2A'
        type = 'port'
    class port2B:
        gridspace = 4
        minY_lat = 34.944
        maxY_lat = 34.945
        minY_long = 136.6419
        maxY_long = 136.6425
        name = '_Yokkaichi_port2B'
        showname = 'port2B'
        type = 'port'
    class port2C:
        gridspace = 4
        minY_lat = 34.9405
        maxY_lat = 34.9415
        minY_long = 136.640
        maxY_long = 136.641
        name = '_Yokkaichi_port2C'
        showname = 'port2C'
        type = 'port'
    port_list = [port1A, port1B, port1C, port1D, port1E, port2A, port2B, port2C]
class Tokyo_bay:
    gridspace = 1
    minY_lat = 35.2
    maxY_lat = 35.7
    minY_long = 139.6
    maxY_long = 140.2
    name = '_Tokyo'
    type = 'bay'
    class port1:
        gridspace = 2
        minY_lat = 35.575
        maxY_lat = 35.615
        minY_long = 140.06
        maxY_long = 140.12
        name = '_Tokyo_port1'
        showname = 'port1'
        type = 'port'
    class port1A:
        gridspace = 3
        minY_lat = 35.600
        maxY_lat = 35.605
        minY_long = 140.095
        maxY_long = 140.100
        name = '_Tokyo_port1A'
        showname = 'port1A'
        type = 'port'
    class port1B:
        gridspace = 3
        minY_lat = 35.595
        maxY_lat = 35.6025
        minY_long = 140.075
        maxY_long = 140.085
        name = '_Tokyo_port1B'
        showname = 'port1B'
        type = 'port'
    class port1C:
        gridspace = 3
        minY_lat = 35.5925
        maxY_lat = 35.6025
        minY_long = 140.1025
        maxY_long = 140.1075
        name = '_Tokyo_port1C'
        showname = 'port1C'
        type = 'port'
    class port1D:
        gridspace = 3
        minY_lat = 35.594
        maxY_lat = 35.596
        minY_long = 140.102
        maxY_long = 140.103
        name = '_Tokyo_port1D'
        showname = 'port1D'
        type = 'port'
    class port1E:
        gridspace = 3
        minY_lat = 35.5935
        maxY_lat = 35.5945
        minY_long = 140.1005
        maxY_long = 140.1015
        name = '_Tokyo_port1E'
        showname = 'port1E'
        type = 'port'
    class port1F:
        gridspace = 3
        minY_lat = 35.590
        maxY_lat = 35.595
        minY_long = 140.110
        maxY_long = 140.115
        name = '_Tokyo_port1F'
        showname = 'port1F'
        type = 'port'
    class port2:
        gridspace = 2
        minY_lat = 35.52
        maxY_lat = 35.57
        minY_long = 140.05
        maxY_long = 140.10
        name = '_Tokyo_port2'
        showname = 'port2'
        type = 'port'    
    class port2A:
        gridspace = 3
        minY_lat = 35.5425
        maxY_lat = 35.5475
        minY_long = 140.0775
        maxY_long = 140.0825
        name = '_Tokyo_port2A'
        showname = 'port2A'
        type = 'port'    
    class port2B:
        gridspace = 4
        minY_lat = 35.533
        maxY_lat = 35.5335
        minY_long = 140.0552
        maxY_long = 140.0557
        name = '_Tokyo_port2B'
        showname = 'port2B'
        type = 'port'
    class port2C:
        gridspace = 4
        minY_lat = 35.5325
        maxY_lat = 35.533
        minY_long = 140.0563
        maxY_long = 140.0568
        name = '_Tokyo_port2C'
        showname = 'port2C'
        type = 'port'
    class port2D:
        gridspace = 4
        minY_lat = 35.53225
        maxY_lat = 35.53275
        minY_long = 140.0567
        maxY_long = 140.0572
        name = '_Tokyo_port2D'
        showname = 'port2D'
        type = 'port'
    class port3:
        gridspace = 2
        minY_lat = 35.50
        maxY_lat = 35.55
        minY_long = 139.90
        maxY_long = 139.95
        name = '_Tokyo_port3'
        showname = 'port3'
        type = 'port'
    port_list = [port1A, port1B, port1C, port1D, port1E, port1F, port2A, port2B, port2C, port2D]
class else_bay:
    class port1:
        gridspace = 4
        minY_lat = 34.354000
        maxY_lat = 34.355000
        minY_long = 133.8390
        maxY_long = 133.8400
        name = '_Else_port'
        showname = 'port1'
        type = 'port'    
    class port2:
        gridspace = 2
        minY_lat = 41.810199 - 0.03
        maxY_lat = 41.810199 + 0.03
        minY_long = 140.704094 - 0.03
        maxY_long = 140.704094 + 0.03
        name = '_Else_port2'
        showname = 'port2'
        type = 'port'
    class port3:
        minY_lat = 35.90643
        maxY_lat = 35.92794
        minY_long = 140.67275
        maxY_long = 140.69263
        name = '_Kashima_port'
    port_list = [port1, port2, port3]

class latlon_parameter:
    POLE_RADIUS = 6356752    # 極半径(短半径)
    EQUATOR_RADIUS = 6378137 # 赤道半径(長半径)
    E = 0.081819191042815790 # 離心率
    E2= 0.006694380022900788 # 離心率の２乗

class ship_status:
    Lpp = 103.8 #[m]
    B   = 16    #[m]
    ## input pp and status
    L_latlon   = Lpp * 0.0000090138
    B_latlon   = B   * 0.0000109544
    ## get X-Y position of ship shape
    X = np.array([-L_latlon/2, L_latlon/4, L_latlon/2,L_latlon/4,-L_latlon/2,-L_latlon/2])
    Y = np.array([-B_latlon/2,-B_latlon/2, 0,         B_latlon/2, B_latlon/2,-B_latlon/2])
    ## convert X-Y to r-theta
    R     = np.empty(6)
    THETA = np.empty(6)
    R[:]     = (X[:] ** 2 + Y[:] ** 2) ** (1/2)
    THETA[:] = np.arctan2(Y[:],X[:])
    shape = {
        'R':R[:],
        'THETA':THETA[:],
        'INTERVAL':12
    }

map_chip = [
    'honshu',
    'shikoku',
    'hokkaidou',
    'hokkaidou_bouhatei1',
    'hokkaidou_bouhatei2',
    'hokkaidou_bouhatei3',
    'hokkaidou_bouhatei4',
    'sadoshima',
    'awazishima',
    'island_sakai1',
    'island_sakai2',
    'kyusyu',
    'shimoshima_kyusyu',
    'kasumigaura',
    'island_tokyo1',
    'island_tokyo2',
    'island_tokyo3',
    'keiyou_seabeath'
]
# filename setting by OS
OS_list = [
    'unknown',
    'run',
    'rest',
    'beathing',
    'unbeathing',
    'lowspeed1',
    'lowspeed2'
]
def convert_to_xy(df, lat_origin, lon_origin, theta_berth):

    lonlat_df = df

    # theta_berth = 0.0 # 17.6 - 90 
    # lon_origin = 136.65065 # 2021/11/12 16:13 fix
    # # 135 + 31.484779127149817 / 60 135.52474631878584
    # lat_origin = 34.97186 # 2021/11/12 16:13 fix
    # # 34 + 49.365327040533202 / 60 34.82275545067555


    xy_array = np.empty((len(lonlat_df), 2))
    for i in range(len(lonlat_df)):
        longitude_point = lonlat_df.loc[lonlat_df.index[i], 'longitude']
        latitude_point = lonlat_df.loc[lonlat_df.index[i], 'latitude']
        longitude_array = np.array([lon_origin, longitude_point])
        latitude_array = np.array([lat_origin, latitude_point])
        distance_min, course_to_north = coord_conv.lat_lon.caldistco(longitude_array, latitude_array)
        distance_meter = distance_min * 1852
        course_radian = (course_to_north - theta_berth) * np.pi / 180
        x_point, y_point = distance_meter * np.cos(course_radian), distance_meter * np.sin(course_radian)
        # slite modification to match GPS value on experiment
        # x_point, y_point = x_point - 0.06352340616454502, y_point - 0.10797887276750123
        xy_array[i] = np.array([x_point, y_point])
    
    xy_df = pd.DataFrame(xy_array, columns = ['x [m]', 'y [m]'])
    # xy_df.to_csv('test/{}_xy_20230922.csv'.format(name))
    return xy_df

    # L = 103.8
    # xy_over_Lpp_df = xy_df / L
    # xy_over_Lpp_df.to_csv('test/{}_xy_over_Lpp.csv'.format(name))

def CONNECT(dict_base, dict_add):
    keylist = list(dict_base.keys())
    # print(keylist)
    for i in range(len(keylist)):
        for key in list(dict_base.keys()):
            base, add = dict_base[key], dict_add[key]
            if isinstance(base, pd.DatetimeIndex):
                dict_base[key] = pd.DatetimeIndex(
                    np.concatenate([base.values, add.values])
                )
            elif isinstance(base, np.ndarray):
                dict_base[key] = np.concatenate([base, add])
            elif isinstance(base, pd.DataFrame):
                dict_base[key] = pd.concat([base, add], ignore_index=True)
            elif isinstance(base, list):
                dict_base[key].extend(add)
            else:
                print(key, type(base))

    return dict_base

def JUDGE_OS(OS_base, OS_next, interval):
    ### run, rest, unknown → run, rest, unknown 9 patern
    last_OS_base  = 0
    first_OS_next = 0
    # get the OS_base's last OS
    for i in range(len(OS_base)-1):
        if not OS_base[-(i+1)] == 0:
            last_OS_base  = OS_base[-(i+1)]
            duration_0_base = i #[min]
            break
    # get the OS_next's first OS
    for i in range(len(OS_next)):
        if not OS_next[i] == 0:
            first_OS_next  = OS_next[i]
            duration_0_next = i #[min]
            break
    ### connect the OS overnight
    # stay 1:run or 2: rest if the duration is shorter than the interval
    duration_0 = duration_0_base + duration_0_next
    OS_judged = 0
    if (last_OS_base ==  first_OS_next) and duration_0 <= interval: # 1:run or 2: rest
        OS_judged = last_OS_base
    else:
        if last_OS_base == 1 and first_OS_next == 1: #1:run to 1:run
            OS_judged = 5 # 5:lowspeed1
        elif last_OS_base == 1 and first_OS_next == 2: #1:run to 2:rest
            OS_judged = 3 # 3:beathing
        elif last_OS_base == 2 and first_OS_next == 1: #2:rest to 1:run
            OS_judged = 4 # 4:unbeathing
        elif last_OS_base == 2 and first_OS_next == 2: #2:rest to 2:rest
            OS_judged = 6 # 6:lowspeed2

    ### save the change of OS_base and OS_next
    OS_base[-(duration_0_base):] = OS_judged
    OS_next[:duration_0_next]  = OS_judged

def INTERPOLATE(distance, speed, dx_range, dx):
    ## linear interpolation
    ## y = alpha * x + beta

    speed_INT = np.zeros((len(dx_range),1))
    for i in range(len(distance) - 1):
        if not (distance[i] == distance[i + 1]):
            alpha = (speed[i] - speed[i + 1])                                 / (distance[i] - distance[i + 1])
            beta  = (distance[i] * speed[i + 1] - speed[i] * distance[i + 1]) / (distance[i] - distance[i + 1])
            for j in range(int(math.floor(distance[i+1]/10)*10), int(math.ceil(distance[i]/10)*10), dx):
                # print(j)
                for k in range(len(dx_range)):
                    if j == dx_range[k]:
                        speed_INT[k,0] = alpha * dx_range[k] + beta
    return speed_INT

def distance(lat, long):
    d = np.zeros(len(lat))
    for i in range(len(d)):
        a_rad_lat = math.radians(lat[i])
        a_rad_lon = math.radians(long[i])
        b_rad_lat = math.radians(lat[-1])
        b_rad_lon = math.radians(long[-1])
        m_lat = (a_rad_lat + b_rad_lat) / 2 # 平均緯度
        d_lat = a_rad_lat - b_rad_lat # 緯度差
        d_lon = a_rad_lon - b_rad_lon # 経度差
        W = math.sqrt(1-latlon_parameter.E2*math.pow(math.sin(m_lat),2))
        M = latlon_parameter.EQUATOR_RADIUS*(1-latlon_parameter.E2) / math.pow(W, 3) # 子午線曲率半径
        N = latlon_parameter.EQUATOR_RADIUS / W # 卯酉線曲率半径
        # d = math.sqrt(math.pow(M*d_lat,2) + math.pow(N*d_lon*math.cos(m_lat),2) + math.pow(point_a.altitude-point_b.altitude,2))
        d[i] = math.sqrt(math.pow(M*d_lat,2) + math.pow(N*d_lon*math.cos(m_lat),2))
    return d

def speed_integral(speed, dt):
    SI = np.zeros(len(speed))
    d  = np.zeros(len(speed))
    for i in range(len(SI)):
        SI[i] = speed[i]* (1852 / 3600) * dt
    d[:] = sum(SI[:])
    for i in range(len(d)):
        d[i] = sum(SI[:]) - sum(SI[:i])
    return d

def SPEED_AVE_SD(array):
    average = np.zeros(len(array))
    SD      = np.zeros(len(array))
    tmp     = np.zeros(len(array))
    
    for i in range(len(array)):
        ## average
        average[i] = sum(array[i,1:]) / (array.shape[1] - 1)
        ## SD
        for j in range(array.shape[1] - 1):
            tmp[i] += (array[i, j + 1] - average[i])**2
        SD[i] = (tmp[i] / (array.shape[1] - 1)) **(1/2)
    return average, SD

def cal_cc(x,y, id, savedir, angle, plot = True): # cal the correlation coefficient between x and y
    os.makedirs(savedir + '/cc_' + str(round(np.rad2deg(angle))), exist_ok = True)
    # for i in range(len(x)):
    #     if math.isnan(y[i]) == False:
    #         print('debug1')

    correlation = np.corrcoef(x,y)
    fit = np.polyfit(x,y,1)
    x_fit = np.array([min(x), max(x)])
    y_fit = np.empty(2)
    y_fit[:] = fit[0] * x_fit[:] + fit[1]
    if plot is True:
        fig = plt.figure(figsize=(4.414,4), dpi=300, linewidth=0, edgecolor='w')
        ax1 = fig.add_subplot(111)
        ax1.scatter(x,y, zorder = 2)
        ax1.plot(x_fit, y_fit, color = 'tomato', zorder = 3)
        ax1.set_xlabel('Y compornent of \n the average of wind vector')
        ax1.set_ylabel(r'$Y\,\rm{[m]}$')
        ax1.set_xlim(-abs(max(x))-0.2, abs(max(x))+0.2)

        ax1.grid()

        # ax1.set_title(id)
        plt.tight_layout()

        fig.savefig(savedir + '/cc_' + str(round(np.rad2deg(angle))) + '/' + id + '.png', pad_inches=0.05)
        plt.close()
    return correlation[0,1], fit

def RENEWXYLIM(t, xy, xmin, xmax, ymin, ymax, tlim):
    tlim = int(max(t[0], -tlim))
    xmin = min(np.amin(xy[tlim:, 1]),xmin)
    ymin = min(np.amin(xy[tlim:, 0]),ymin)
    xmax = max(np.amax(xy[tlim:, 1]),xmax)
    ymax = max(np.amax(xy[tlim:, 0]),ymax)
    return xmin, xmax, ymin, ymax

def expand_lim(min, max, ratio):
    tmp = (max + min)/2
    diff = abs(tmp - min)
    min = tmp - diff * ratio
    max = tmp + diff * ratio
    return min, max

def GETFINAL(df_rest_all, files, path):
    lat_tmp  = []
    long_tmp = []
    time_tmp = []
    psi_tmp  = [] #[deg]

    for file_i in tqdm.tqdm(range(len(files))):
        file_id = Path(files[file_i]).stem
        file_id = file_id.split('_')[0] + file_id.split('_')[1]
        date_id = datetime.datetime.strptime(file_id, '%Y%m%d%H%M')
        for i in range(len(df_rest_all)):
            if date_id == df_rest_all.iloc[i,0]:
                lat_tmp.append(df_rest_all.iloc[i,1])
                long_tmp.append(df_rest_all.iloc[i,2])
                time_tmp.append(df_rest_all.iloc[i,3])
                psi_tmp.append(df_rest_all.iloc[i,4])
                break
    lat  = np.mean(lat_tmp)
    long = np.mean(long_tmp)
    time = np.mean(time_tmp)
    psi  = np.mean(psi_tmp)

    ## make csv file
    df = pd.DataFrame([[
        lat,
        long,
        time,
        psi]],
        columns = ['Latitude', 'Longitude', 'time[min]', 'Psi[deg]'],
        index = None
        )
    df.to_csv(path, index = None)
def RotateAroundOriginal(x, y, rad):
    xx = x * np.cos(rad) - y * np.sin(rad)
    yy = x * np.sin(rad) + y * np.cos(rad)
    return xx, yy

def exp_func(x, a, b):
    return b*(x**a)

def exp_fit(val1_quan, val2_quan):
    # maxfev：関数の呼び出しの最大数, check_finite：Trueの場合NaNが含まれている場合はValueError発生
    l_popt, l_pcov = curve_fit(exp_func, val1_quan, val2_quan, maxfev=10000, check_finite=False)
    return exp_func(val1_quan, *l_popt),l_popt

def load_target_ship_shape_parameter(filepath, interval):
    df = pd.read_csv(filepath)
    X = df['x'].values
    Y = df['y'].values
    R     = np.empty(len(X))
    THETA = np.empty(len(X))
    R[:] = (X[:] ** 2 + Y[:] ** 2) ** (1/2)
    THETA[:] = np.arctan2(Y[:],X[:])
    ship_shape = {
        'R':R[:],
        'THETA':THETA[:] - np.pi/2,
        'INTERVAL':interval
    }
    return ship_shape

def Angle_mean_variance(array): # https://gri.jp/report/engineering/12171
    # input must be written by rad!
    for i in range(len(array)):
        if array[i] >= np.pi * 2:
            print('Check if the angles are written in [rad], not [deg]!!!')
            break
    C = np.empty(len(array)); C[:] = np.cos(array[:])
    S = np.empty(len(array)); S[:] = np.sin(array[:])

    CC = np.sum(C) / len(array); SS = np.sum(S) / len(array)
    RR = (CC ** 2 + SS ** 2) ** (1/2)

    average_direction = np.arctan2(np.sum(S), np.sum(C))
    variance          = 1 - RR

    return average_direction, variance

def mps2kts(value_mps):
    value_kts = value_mps * 3600 / 1852
    return value_kts

def kts2mps(value_kts):
    value_mps = value_kts * 1852 / 3600 #1[kts] = 1.852[km/h] * 1000[m/km] / 3600[h/s]
    return value_mps




