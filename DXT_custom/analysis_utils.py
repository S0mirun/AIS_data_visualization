### 後処理スクリプト(guideline.py, veering.py 等)用の関数
# 元: Program/subroutine.py（DXT.py 本体では使わない）
# coord_conv(Linux用f2pyバイナリ)は Mac で読み込めないため、
# Program/latlonconv.f90 の CalDistCo を Python(numpy) に移植した caldistco を使う
import os
import math
import datetime
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import tqdm
from scipy.optimize import curve_fit


def caldistco(ALong, ALat):
    """latlonconv.f90 CalDistCo の移植（漸長緯度航法）.
    ALong, ALat: [start, end] (deg) の組。end 側は配列でもよい.
    return: dist(海里=min, *1852でm), co(deg, north=0)"""
    DR = np.pi / 180.0
    eps = np.finfo(float).eps
    lon1, lon2 = ALong[0], np.asarray(ALong[1], dtype=float)
    lat1, lat2 = ALat[0],  np.asarray(ALat[1],  dtype=float)
    AM1 = 7915.7045 * np.log10(np.tan((45.0 + lat1 / 2.0) * DR))
    AM2 = 7915.7045 * np.log10(np.tan((45.0 + lat2 / 2.0) * DR))
    AMD    = AM2 - AM1
    ALatD  = lat2 - lat1
    ALongD = (lon2 - lon1) * 60.0
    ALatM  = (lat2 + lat1) / 2.0
    ADep   = ALongD * np.cos(ALatM * DR)
    # course by middle latitude sailing
    co = np.where((np.abs(ADep) <= eps) & (np.abs(ALatD) <= eps), 0.0, np.arctan2(ADep / 60.0, ALatD))
    co = np.where(co < 0.0, co + 2.0 * np.pi, co) / DR
    # traveled distance
    dist_mid = np.sqrt((ALatD * 60.0) ** 2 + ADep ** 2)
    co_merc = np.where((np.abs(ALongD) <= eps) & (np.abs(AMD) <= eps), 0.0, np.arctan2(ALongD, AMD))
    co_merc = np.where(co_merc < 0.0, co_merc + 2.0 * np.pi, co_merc) / DR
    with np.errstate(divide='ignore', invalid='ignore'):
        dist_merc = np.abs(ALatD * 60.0 / np.cos(co_merc * DR))
    use_mid = ((co >= 89.0) & (co <= 91.0)) | ((co >= 269.0) & (co <= 271.0))
    dist = np.where(use_mid, dist_mid, dist_merc)
    co   = np.where(use_mid, co, co_merc)
    return dist, co


class latlon_parameter:
    POLE_RADIUS = 6356752    # 極半径(短半径)
    EQUATOR_RADIUS = 6378137 # 赤道半径(長半径)
    E = 0.081819191042815790 # 離心率
    E2= 0.006694380022900788 # 離心率の２乗

def convert_to_xy(df, lat_origin, lon_origin, theta_berth):

    lonlat_df = df

    # theta_berth = 0.0 # 17.6 - 90 
    # lon_origin = 136.65065 # 2021/11/12 16:13 fix
    # # 135 + 31.484779127149817 / 60 135.52474631878584
    # lat_origin = 34.97186 # 2021/11/12 16:13 fix
    # # 34 + 49.365327040533202 / 60 34.82275545067555


    # 修正: 1点ずつの呼び出しを、移植した caldistco でまとめて計算
    longitude_point = lonlat_df['longitude'].to_numpy(dtype=float)
    latitude_point  = lonlat_df['latitude'].to_numpy(dtype=float)
    distance_min, course_to_north = caldistco([lon_origin, longitude_point], [lat_origin, latitude_point])
    distance_meter = distance_min * 1852
    course_radian = (course_to_north - theta_berth) * np.pi / 180
    xy_array = np.empty((len(lonlat_df), 2))
    xy_array[:, 0] = distance_meter * np.cos(course_radian)
    xy_array[:, 1] = distance_meter * np.sin(course_radian)
    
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
