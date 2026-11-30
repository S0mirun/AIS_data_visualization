import numpy as np
import pandas as pd
import datetime as dt
import datetime
import math
from decimal import Decimal
import matplotlib.pyplot as plt
import matplotlib.ticker as ptick
import pickle
import coord_conv

def INPUT_DATA(csv_filepath, L, B):
    ## read csv file of 1day and get data, for example; LATLONG(deg) and date
    # CAUTION: raw csv data is encoded by shift-JIS, but VScode cannot show them in UI(but can read with encoding="shift-jis")
    df = pd.read_csv(csv_filepath
        , encoding='shift-JIS'
        )

    # initialize 
    DATE = dt.datetime.strptime(str(df['日付'][0]), '%Y/%m/%d')
    TIME = pd.date_range(
    start = DATE
    , end = DATE + datetime.timedelta(days=1) - datetime.timedelta(minutes=1)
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
    name = ['GPS方位', 'ジャイロ方位', 'GPS船速', 'ログ船速', '風向', '風速']
    for name in name:
        df[name] = pd.to_numeric(df[name],errors= 'coerce').fillna(0)
    # check the continuity of the AIS log, and interpolate loss
    # check that AIS not act at 23:59. If not, append the last log to dataframe
    if not df['時刻'][len(df)-1] == TIME[-1].strftime('%X'):
        df_last = pd.DataFrame(
            data = {
                '日付': [df['日付'][len(df)-1]],
                '時刻':[TIME[-1].strftime('%X')],
                '緯度':[df['緯度'][len(df)-1]],
                '経度':[df['経度'][len(df)-1]],
                'GPS方位':[df['GPS方位'][len(df)-1]],
                'ジャイロ方位':[df['ジャイロ方位'][len(df)-1]],
                'GPS船速':[df['GPS船速'][len(df)-1]],
                'ログ船速':[df['ログ船速'][len(df)-1]],
                '風向':[0.0],
                '風速':[0.0]
            })
        df = pd.concat([df, df_last], ignore_index = True)
    error_sw = 1 # 0: AIS act, 1: AIS not act, 2: AIS not act from 00:00
    ni  = 0
    nni = 0
    AIS_OFF = []
    AIS_OFF_i = []
    for i in range(step_len):
        while True:
            date_i = int(dt.datetime.strptime(str(df['時刻'][ni]), '%H:%M:%S').strftime('%H%M%S'))
            if date_i % 100 == 0:
                break
            else:
                ni += 1
                nni += 1
        # print(date_i)
        # print(TIME[i])
        if date_i == int(TIME[i].strftime('%H%M%S')):
            if error_sw == 2:
                for j in range(i):
                    NORTH_LATITUDE_DECIMAL[j] = CONVERT_LATLONG_FROM_DM_TO_D(df['緯度'][ni])
                    EAST_LONGITUDE_DECIMAL[j] = CONVERT_LATLONG_FROM_DM_TO_D(df['経度'][ni])
                    HEAD_ANGLE_GPS[j]         = df['GPS方位'][ni]
                    HEAD_ANGLE_GYRO[j]        = df['ジャイロ方位'][ni]
                    SHIP_SPEED_GPS[j]         = df['GPS船速'][ni]
                    SHIP_SPEED_LOG[j]         = df['ログ船速'][ni]
                    WIND_DIRECTION_DEG[j]     = df['風向'][ni]
                    WIND_VELOCITY_MPS[j]      = df['風速'][ni]

            NORTH_LATITUDE_DECIMAL[i] = CONVERT_LATLONG_FROM_DM_TO_D(df['緯度'][ni])
            EAST_LONGITUDE_DECIMAL[i] = CONVERT_LATLONG_FROM_DM_TO_D(df['経度'][ni])
            HEAD_ANGLE_GPS[i]         = df['GPS方位'][ni]
            HEAD_ANGLE_GYRO[i]        = df['ジャイロ方位'][ni]
            SHIP_SPEED_GPS[i]         = df['GPS船速'][ni]
            SHIP_SPEED_LOG[i]         = df['ログ船速'][ni]
            WIND_DIRECTION_DEG[i]     = df['風向'][ni]
            WIND_VELOCITY_MPS[i]      = df['風速'][ni]
            error_sw = 0
            ni += 1
        elif i == 0 or error_sw == 2:
            error_sw = 2
        else:
            NORTH_LATITUDE_DECIMAL[i] = NORTH_LATITUDE_DECIMAL[ni-(nni+1)]
            EAST_LONGITUDE_DECIMAL[i] = EAST_LONGITUDE_DECIMAL[ni-(nni+1)]
            HEAD_ANGLE_GPS[i]         = df['GPS方位'][ni-(nni+1)]
            HEAD_ANGLE_GYRO[i]        = df['ジャイロ方位'][ni-(nni+1)]
            SHIP_SPEED_GPS[i]         = df['GPS船速'][ni-(nni+1)]
            SHIP_SPEED_LOG[i]         = df['ログ船速'][ni-(nni+1)]
            WIND_DIRECTION_DEG[i]     = df['風向'][ni-(nni+1)]
            WIND_VELOCITY_MPS[i]      = df['風速'][ni-(nni+1)]
            error_sw = 1

        if error_sw == 1 or error_sw == 2: # AIS not act
            AIS_OFF.append(TIME[i])
            AIS_OFF_i.append(i)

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

    MS_NORTH_LATITUDE_DECIMAL, MS_EAST_LONGITUDE_DECIMAL = GET_MIDSHIP_LATLONG(NORTH_LATITUDE_DECIMAL, EAST_LONGITUDE_DECIMAL, HEAD_ANGLE_GYRO, L, B)

    TIME_SHERIES_DATA = {
    'TIME'                        : TIME
    , 'NORTH_LATITUDE_DECIMAL'    : NORTH_LATITUDE_DECIMAL
    , 'EAST_LONGITUDE_DECIMAL'    : EAST_LONGITUDE_DECIMAL
    , 'MS_NORTH_LATITUDE_DECIMAL' : MS_NORTH_LATITUDE_DECIMAL
    , 'MS_EAST_LONGITUDE_DECIMAL' : MS_EAST_LONGITUDE_DECIMAL
    , 'HEAD_ANGLE_GPS'            : HEAD_ANGLE_GPS
    , 'HEAD_ANGLE_GYRO'           : HEAD_ANGLE_GYRO
    , 'SHIP_SPEED_GPS'            : SHIP_SPEED_GPS
    , 'SHIP_SPEED_LOG'            : SHIP_SPEED_LOG
    , 'WIND_DIRECTION_DEG'        : WIND_DIRECTION_DEG
    , 'WIND_VELOCITY_MPS'         : WIND_VELOCITY_MPS
    , 'AIS_OFF'                   : AIS_OFF
    , 'AIS_OFF_START'             : OFF_start
    , 'AIS_OFF_END'               : OFF_end
    , 'AIS_OFF_i'                 : AIS_OFF_i
    }

    return TIME_SHERIES_DATA

def GET_BERTHING_DATA(TIME_SHERIES_DATA, traj_real_X, traj_real_Y, t_start, t_end):

    for i in range(len( TIME_SHERIES_DATA['HEAD_ANGLE_GYRO'][t_start:t_end])):
        if TIME_SHERIES_DATA['HEAD_ANGLE_GYRO'][t_start + i] >= 180:
            TIME_SHERIES_DATA['HEAD_ANGLE_GYRO'][t_start + i] = TIME_SHERIES_DATA['HEAD_ANGLE_GYRO'][t_start + i] - 360
    TIME_SHERIES_DATA['psi'] = np.deg2rad(TIME_SHERIES_DATA['HEAD_ANGLE_GYRO'][t_start:t_end])
    TIME_SHERIES_DATA['u']   = TIME_SHERIES_DATA['SHIP_SPEED_LOG'][t_start:t_end] *1852 / 3600


    dist_X = np.zeros(len(TIME_SHERIES_DATA['psi']))
    dist_Y = np.zeros(len(TIME_SHERIES_DATA['psi']))
    u2     = np.zeros(len(TIME_SHERIES_DATA['psi']))
    vm     = np.zeros(len(TIME_SHERIES_DATA['psi']))
    r      = np.zeros(len(TIME_SHERIES_DATA['psi']))

    for i in range(len(TIME_SHERIES_DATA['psi']) - 1):
        dist_X[i] = (traj_real_X[i+1] - traj_real_X[i]) / 60
        dist_Y[i] = (traj_real_Y[i+1] - traj_real_Y[i]) / 60
        r[i]      = (TIME_SHERIES_DATA['psi'][i+1] - TIME_SHERIES_DATA['psi'][i]) / 60
    dist_X[-1] = dist_X[-2]
    dist_Y[-1] = dist_Y[-2]

    for i in range(len(TIME_SHERIES_DATA['psi'])):
        u2[i]  = dist_Y[i] * np.sin(TIME_SHERIES_DATA['psi'][i]) + dist_X[i] * np.cos(TIME_SHERIES_DATA['psi'][i])
        vm[i]  = dist_Y[i] * np.cos(TIME_SHERIES_DATA['psi'][i]) - dist_X[i] * np.sin(TIME_SHERIES_DATA['psi'][i])

    TIME_SHERIES_DATA['u2'] = u2
    TIME_SHERIES_DATA['vm'] = vm
    TIME_SHERIES_DATA['r']  = r

def CONVERT_LATLONG_FROM_DM_TO_D(string):
    # N = +. S = - and E = +, W = -
    deg = float(string.split("°")[0])
    min = float(str(string.split("°")[1]).split("’")[0]) / 60
    if str(str(string.split("°")[1]).split(".")[1]).split("’")[1] == 'N' or str(str(string.split("°")[1]).split(".")[1]).split("’")[1] == 'E':
        direction_sign = 1
    elif str(str(string.split("°")[1]).split(".")[1]).split("’")[1] == 'S' or str(str(string.split("°")[1]).split(".")[1]).split("’")[1] == 'W':
        direction_sign = -1
    LATLONG_DECIMAL = (deg + min) * direction_sign

    return LATLONG_DECIMAL

def CONVERT_LATLONG_FROM_D_TO_DM(decimal, type):
    # N = +. S = - and E = +, W = -
    deg = math.floor(decimal)
    min = round(((decimal - deg) * 60), 4)
    if decimal >= 0 and type == 'latitude':
        direction = 'N'
    elif decimal < 0 and type == 'latitude':
        direction = 'S'
    elif decimal >= 0 and type == 'longitude':
        direction = 'E'
    elif decimal < 0 and type == 'longitude':
        direction = 'W'
    string = str(deg) + "°" + str(min).ljust(7, '0') + "’" + direction

    return string
    
def OUTPUT_LATLONG_D_TO_CSV(EAST_LONGITUDE_DECIMAL, NORTH_LATITUDE_DECIMAL, csv_filepath):
    df_LATT = pd.Series(NORTH_LATITUDE_DECIMAL, name = '北緯')
    df_LONG = pd.Series(EAST_LONGITUDE_DECIMAL, name = '東経')

    df = pd.concat([df_LATT, df_LONG], axis = 1)
    df.to_csv(csv_filepath)

def READ_LATLONG(csv_filepath):
    df = pd.read_csv(csv_filepath, header = None, names = ['EAST_LONGITUDE', 'NORTH_LATITUDE', 'dummy'])
    EAST_LONGITUDE = df['EAST_LONGITUDE']
    NORTH_LATITUDE = df['NORTH_LATITUDE']

    return EAST_LONGITUDE, NORTH_LATITUDE

def GET_MIDSHIP_LATLONG(lat, long, psi, L, B):
    X_gps = 14 # distance from port-side[m]
    Y_gps = 24 # distance from stern[m]
    ms_lat  = np.empty(len(lat))
    ms_long = np.empty(len(lat))
    ms_lat[:]  = - ((B/2) - X_gps ) * np.cos(np.deg2rad(90 - psi[:])) + ((L/2) - Y_gps) * np.sin(np.deg2rad(90 - psi[:]))
    ms_long[:] =   ((B/2) - X_gps ) * np.sin(np.deg2rad(90 - psi[:])) + ((L/2) - Y_gps) * np.cos(np.deg2rad(90 - psi[:]))
    ms_lat[:]  = lat[:]  + (ms_lat[:]  * 360 / (40000 * 1000))
    ms_long[:] = long[:] + (ms_long[:] * 360 / (40000 * 1000 * np.cos(np.deg2rad(ms_lat[:]))))
    return ms_lat, ms_long

def INPUT_DATA_F(csv_filepath):
        df = pd.read_csv(csv_filepath
        #, encoding="shift-jis"
        )

        # initialize
        step_len = len(df['time'])
        TIME   = np.zeros(step_len)
        X      = np.zeros(step_len)
        u      = np.zeros(step_len)
        Y      = np.zeros(step_len)
        vm     = np.zeros(step_len)
        psi    = np.zeros(step_len)
        r      = np.zeros(step_len)
        delta_d  = np.zeros(step_len)
        n_prop_d = np.zeros(step_len)
        delta_r  = np.zeros(step_len)
        n_prop_r = np.zeros(step_len)
        n_bt   = np.zeros(step_len)
        n_st   = np.zeros(step_len)
        windd  = np.zeros(step_len)
        windv  = np.zeros(step_len)

        TIME[:]   = df['time'][:]
        X[:]      = df[' X'][:]
        u[:]      = df[' u'][:]
        Y[:]      = df[' Y'][:]
        vm [:]    = df[' vm'][:]
        psi[:]    = df[' psi'][:]
        r[:]      = df[' r'][:]
        delta_d[:]  = df[' delta_rudder(direction)'][:]
        n_prop_d[:] = df[' n_prop(direction)'][:]
        delta_r[:]  = df[' delta_rudder(real)'][:]
        n_prop_r[:] = df[' n_prop(real)'][:]
        n_bt[:]   = df[' n_bt'][:]
        n_st[:]   = df[' n_st'][:]
        #windd[:]  = df[''][:]
        #windv[:]  = df[''][:]

        TIME_SHERIES_DATA_F = {
        'TIME'     : TIME
        , 'X'      : X
        , 'u'      : u
        , 'Y'      : Y
        , 'vm'     : vm
        , 'psi'    : psi
        , 'r'      : r
        , 'delta'  : delta_d
        , 'n_prop' : n_prop_d
        , 'delta_real'  : delta_r
        , 'n_prop_real' : n_prop_r
        , 'n_bt'   : n_bt
        , 'n_st'   : n_st
        }

        return TIME_SHERIES_DATA_F

def READ_SETTINGS(file_path):
    Settings = {}
    Settings['x_WP']       = []
    Settings['U_WP']       = []
    Settings['y_WP']       = []
    Settings['psi_WP']     = []
    Settings['r_WP']       = []
    Settings['d_WP_tol']   = []
    Settings['U_WP_tol']   = []
    Settings['psi_WP_tol'] = []
    Settings['r_WP_tol']   = []
    Settings['margin']     = []

    value_name = ('tmin', 'tmax', 'rps_sw', 'bt_sw', 'st_sw', 'max_rudder_angle', 'max_prop_rev', 'max_bt', 'max_st', 'dtc', 'dts', 'obj_type', 'w1', 'w2', 'w3', 'W_WP_pen', 'margin', 'input_format', 'local_coord_origin', 'offset',
    'start_point', 'end_point', 'berth_type', 'berth_num', 'tolerance', 'wind_sw', 'windd', 'windv', 'n_WP', 'x_WP', 'y_WP', 'd_WP_tol', 'psi_WP', 'psi_WP_tol', 'U_WP', 'U_WP_tol', 'r_WP', 'r_WP_tol')
    f = open(file_path,'r')

    f.readline()
    f.readline()
    f.readline()
    for i in range(len(value_name)):
        if value_name[i] == 'berth_num':
            Settings['berth_num'] = int(get_value_from_txt(f))
            Settings['berth_point_num'] = np.empty(Settings['berth_num'], dtype = 'int')
            for j in range(Settings['berth_num']):
                Settings['berth_point_num'][j] = int(get_value_from_txt(f))
                Settings['berth_point{0}'.format(j+1)] = np.empty((Settings['berth_point_num'][j], 2))
                for k in range(Settings['berth_point_num'][j]):
                    Settings['berth_point{0}'.format(j+1)][k,:] = get_XY_from_txt(f)
        elif value_name[i] == 'n_WP':
            Settings['n_WP'] = int(get_value_from_txt(f))
        elif value_name[i] == 'x_WP':
            for j in range(Settings['n_WP']):
                Settings[value_name[i]].append(float(get_value_from_txt(f)))
        elif value_name[i] == 'y_WP':
            for j in range(Settings['n_WP']):
                Settings[value_name[i]].append(float(get_value_from_txt(f)))
        elif value_name[i] == 'U_WP':
            for j in range(Settings['n_WP']):
                Settings[value_name[i]].append(float(get_value_from_txt(f)))
        elif value_name[i] == 'psi_WP':
            for j in range(Settings['n_WP']):
                Settings[value_name[i]].append(float(get_value_from_txt(f)))
        elif value_name[i] == 'r_WP':
            for j in range(Settings['n_WP']):
                Settings[value_name[i]].append(float(get_value_from_txt(f)))
        elif value_name[i] == 'd_WP_tol':
            for j in range(Settings['n_WP']):
                 Settings[value_name[i]].append(float(get_value_from_txt(f)))
        elif value_name[i] == 'U_WP_tol':
            for j in range(Settings['n_WP']):
                 Settings[value_name[i]].append(float(get_value_from_txt(f)))
        elif value_name[i] == 'psi_WP_tol':
            for j in range(Settings['n_WP']):
                 Settings[value_name[i]].append(float(get_value_from_txt(f)))
        elif value_name[i] == 'r_WP_tol':
            for j in range(Settings['n_WP']):
                Settings[value_name[i]].append(float(get_value_from_txt(f)))
        elif value_name[i] == 'w_WP_pen':
            Settings[value_name[i]].append(float(get_value_from_txt(f)))
        elif '_sw' in value_name[i] or '_num' in value_name[i] or '_type' in value_name[i] or value_name[i] == 'input_format' or value_name[i] == 'local_coord_origin':
            Settings[value_name[i]] = int(get_value_from_txt(f))
        elif value_name[i] == 'w3':
            Settings[value_name[i]] = np.empty(3) # L, U, psi
            for j in range(3):
                Settings[value_name[i]][j] = float(get_value_from_txt(f))
        elif value_name[i] == 'margin':
            Settings[value_name[i]] = np.empty(7) # max_ling, max_short, min, max_width, min_width, max_speed, min_speed
            for j in range(7):
                Settings[value_name[i]][j] = float(get_value_from_txt(f))
        elif value_name[i] == 'offset':
            Settings[value_name[i]] = np.empty(2) # X, Y
            for j in range(2):
                Settings[value_name[i]][j] = float(get_value_from_txt(f))
        elif value_name[i] == 'start_point':
            Settings[value_name[i]] = np.empty(6) # X, u, Y, vm, psi, r
            for j in range(6):
                Settings[value_name[i]][j] = float(get_value_from_txt(f))
        elif value_name[i] == 'end_point':
            Settings[value_name[i]] = np.empty(6) # X, u, Y, vm, psi, r
            for j in range(6):
                Settings[value_name[i]][j] = float(get_value_from_txt(f))
        elif value_name[i] == 'tolerance':
            Settings[value_name[i]] = np.empty(6) # X, u, Y, vm, psi, r
            for j in range(6):
                Settings[value_name[i]][j] = float(get_value_from_txt(f))
        else:
            Settings[value_name[i]] = float(get_value_from_txt(f))

    f.close()

    return Settings

def isint(data):
    if math.isinf(data) == False:
        try:
            int(data)
        except ValueError:
            return False
        else:
            return True
    else:
        return False

def isfloat(data):
    try:
        float(data)
    except ValueError:
        return False
    else:
        return True

def judge(data):
    if isfloat(data) == True:
        data = float(data)
    if isint(data) == True:
        data2 = int(data)
        if data2 == data :
            data = data2
    return data

def get_value_from_txt(f):
    while True:
        txt = f.readline()
        txt = (''.join(txt.splitlines()))
        txt = txt.replace(' ', '')
        txt = txt.split('!')
        if '--' in txt[0] or txt[0] == '':
            pass
        else:
            break
    return txt[0]

def get_XY_from_txt(f):
    while True:
        txt = f.readline()
        txt = (''.join(txt.splitlines()))
        txt = txt.replace(' ', '')
        txt = txt.split('!')
        txt = txt[0].split(',')
        if '--' in txt or txt == '':
            pass
        else:
            break
    return float(txt[0]), float(txt[1])

def convert_to_xy(name):

    lonlat_df = pd.read_csv('mapdata/yokkaichi_csv_files/{}.csv'.format(name))

    theta_berth = 0.0
    lon_origin = 136.65065 # 2021/11/12 16:13 fix
    # 135 + 31.484779127149817 / 60 135.52474631878584
    lat_origin = 34.97186 # 2021/11/12 16:13 fix
    # 34 + 49.365327040533202 / 60 34.82275545067555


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
    xy_df.to_csv('mapdata/yokkaichi_csv_files/{}_xy.csv'.format(name))

    L = 103.8
    xy_over_Lpp_df = xy_df / L
    xy_over_Lpp_df.to_csv('mapdata/yokkaichi_csv_files/{}_xy_over_Lpp.csv'.format(name))

def READ_OUTPUTCMAES(dim, filename):
    itr            = []
    itr_num        = 0
    arffeas        = []
    arf            = []
    df             = []
    dx             = []
    sigma          = []

    f = open(filename,'r')
    while True:
        data = f.readline()
        if '#' in data:
            continue
        else:
            data = (''.join(data.splitlines()))
            sep = ' '
            data = data.split(sep)
            data = [x for x in data if x]
            if len(data) == 0 :
                break
            else :
                dim_check = len(data)
                n = int(data[0])
                itr.append(n)
                itr_num += 1
    f.close()

    # if dim_check == 6 + 3 * dim :
    #     print('dim check OK')
    # else :
    #     print('dim check NG')


    vecD      = np.empty((itr_num, dim))
    xmean     = np.empty((itr_num, dim))
    diagSqrtC = np.empty((itr_num, dim))

    f = open(filename,'r')
    for i in range(itr_num + 1):
        if i%10 == 0:
            i_real = 10*i
            print( i_real )
        ERROR_SWITCH = 0
        data = f.readline()
        if '#' in data:
            continue
        else:
            data = (''.join(data.splitlines()))
            sep = ' '
            data = data.split(sep)
            data = [x for x in data if x]
            if len(data) == 0 :
                break

            for j in range(len(data)) :
                if ERROR_SWITCH == 0 :
                    data[j] = judge(data[j])
                    if isinstance(data[j],(int,float)) == False :
                        ERROR_SWITCH = 1
                    elif math.isnan(data[j]) == True or math.isinf(data[j]) == True :
                        ERROR_SWITCH = 1

            if ERROR_SWITCH == 0 :
                arffeas.append(data[1])
                arf.append(data[2])
                df.append(data[3])
                dx.append(data[4])
                sigma.append(data[5])
                for k in range(dim):
                    vecD[i-1,k]      = data[k+6]
                    xmean[i-1,k]     = data[k+6+dim]
                    diagSqrtC[i-1,k] = data[k+6+2*dim]

            elif ERROR_SWITCH == 1 and i == 1 :
                arffeas.append(0)
                arf.append(0)
                df.append(0)
                dx.append(0)
                sigma.append(0)
                for k in range(dim):
                    vecD[i-1,k]      = 0
                    xmean[i-1,k]     = 0
                    diagSqrtC[i-1,k] = 0

            elif ERROR_SWITCH == 1 and not i == 1 :
                arffeas.append(arffeas[-1])
                arf.append(arf[-1])
                df.append(df[-1])
                dx.append(dx[-1])
                sigma.append(sigma[-1])
                for k in range(dim):
                    vecD[i-1,k]      = vecD[i-2,k]
                    xmean[i-1,k]     = xmean[i-2,k]
                    diagSqrtC[i-1,k] = diagSqrtC[i-2,k]
    f.close()

    #  choose minJ
    minj = arffeas.index(min(arffeas))
    minVal_itr = itr[minj]
    minarffeas     = min(arffeas)

    sigma_sqrt_eigC = np.empty((itr_num, dim))
    sigma_sqrt_diagC = np.empty((itr_num, dim))

    for i in range(itr_num):
        sigma_sqrt_eigC[i,:] = sigma[i] * vecD[i,:]
        sigma_sqrt_diagC[i,:] = sigma[i] * diagSqrtC[i, :]

    # choose optimized X as Xopt
    Xopt = np.empty([1,dim])
    Xopt[:] = xmean[minj,:]

    # Set itrplot
    Npower = int( math.log10(itr[-1]))
    itrplot = Decimal(itr[-1])
    check = '1e{}'
    check = check.format(Npower)
    itrplot = int(itrplot.quantize(Decimal(check)))
    if itrplot < itr[-1]:
        itrplot = itrplot + 10 ** (Npower)

    # save data as .pickle file

    Dim = {'dim' : dim}

    Xopt = {'Xopt' : Xopt}

    Cmaresult = {}
    Cmaresult['minj']             = minj
    Cmaresult['minarffeas']       = minarffeas
    Cmaresult['itr']              = itr
    Cmaresult['arffeas']          = arffeas
    Cmaresult['arf']              = arf
    Cmaresult['df']               = df
    Cmaresult['dx']               = dx
    Cmaresult['sigma']            = sigma
    Cmaresult['vecD']             = vecD
    Cmaresult['xmean']            = xmean
    Cmaresult['diagSqrtC']        = diagSqrtC
    Cmaresult['sigma_sqrt_eigC']  = sigma_sqrt_eigC
    Cmaresult['sigma_sqrt_diagC'] = sigma_sqrt_diagC
    Cmaresult['itrplot']          = itrplot
    Cmaresult['Npower']           = Npower

    # pickle_dump(Dim,'./optoutput/Dim.pickle')
    # pickle_dump(Settings,'./optoutput/Settings.pickle')
    # pickle_dump(Xopt,'./optoutput/Xopt.pickle')
    # pickle_dump(Cmaresult,'./optoutput/Cmaresult.pickle')

    # print('--Completed saving pickle file')

    return Xopt,Cmaresult

def PLOT_CONV(Dim,Cmaresult,dirname, obj, case_ID):
    # Display results
    plt.rcParams['font.family'] = 'Times New Roman'
    plt.rcParams['xtick.direction'] = 'in'
    plt.rcParams['ytick.direction'] = 'in'
    plt.rcParams['xtick.major.width'] = 1.0
    plt.rcParams['ytick.major.width'] = 1.0
    plt.rcParams['mathtext.fontset'] = 'stix'
    plt.rcParams['font.size'] = 15
    plt.rcParams['axes.linewidth'] = 1.0

    # cal x axis notch
    x_num = int(Cmaresult['itrplot'] / (10 ** Cmaresult['Npower']))
    x_notch = []
    for i in range(x_num + 1):
        x_range = float((i) * (10 ** Cmaresult['Npower']))
        x_notch.append(x_range)

    # cal difference arffreas - minarffreas as Dif
    Dif = []
    for i in range(len(Cmaresult['arffeas'])):
        Dif_i = Cmaresult['arffeas'][i] - Cmaresult['minarffeas']
        Dif.append(Dif_i)

    # set figsize
    fig = plt.figure(figsize=(12.8, 9.6), dpi=100, linewidth=0, edgecolor='w')


    # arffeas vs itr
    ax1 = fig.add_subplot(221)
    ax1.plot(Cmaresult['itr'],Cmaresult['arffeas'],color = "k",label = r'$J_1$')

    ax1.set_xlim(0,Cmaresult['itrplot'])
    ax1.set_xticks(x_notch)
    ax1.set_xlabel('Iteration')
    ax1.xaxis.set_major_formatter(ptick.ScalarFormatter(useMathText=True))
    ax1.ticklabel_format(style='sci',axis='x',scilimits=(0,0))

    ax1.set_yscale('log')
    ax1.set_ylim(Cmaresult['minarffeas'],1e12)
    # ax1.set_ylim(1e3,1e6)

    plt.grid(which='major',color='k',linestyle='--',linewidth = 0.4,alpha = 0.5)
    plt.grid(which='minor',color='k',linestyle='--',linewidth = 0.3,alpha = 0.5)

    ax1.legend(loc = "upper right")
    ax1.text(0,1e12,"\n total iteration = " + str(Cmaresult['itr'][-1]) + "\n min arffeas = " + str(Cmaresult['minarffeas']) + "\n reference object value = " + str(obj)
    , verticalalignment = "top", multialignment = "left")

    # arffeas - min of arffeas vs itr
    ax2 = fig.add_subplot(222)
    ax2.plot(Cmaresult['itr'],Dif,color = "k",label = r'$J_1 - \mathrm{min}[J_1]$')

    ax2.set_xlim(0,Cmaresult['itrplot'])
    ax2.set_xticks(x_notch)
    ax2.set_xlabel('Iteration')
    ax2.xaxis.set_major_formatter(ptick.ScalarFormatter(useMathText=True))
    ax2.ticklabel_format(style='sci',axis='x',scilimits=(0,0))

    ax2.set_yscale('log')
    ax2.set_ylim(1e-1,1e12)
    ax2.set_yticks([1e0,1e4,1e8,1e12])

    plt.grid(which='major',color='k',linestyle='--',linewidth = 0.4,alpha = 0.5)
    plt.grid(which='minor',color='k',linestyle='--',linewidth = 0.3,alpha = 0.5)

    ax2.legend(loc = "upper right")

    # sigma_sqrt_C vs itr
    ax3 = fig.add_subplot(223)
    for i in range(Dim) :
        ax3.plot(Cmaresult['itr'],Cmaresult['sigma_sqrt_eigC'][:,i],color = "k")

    ax3.set_xlim(0,Cmaresult['itrplot'])
    ax3.set_xticks(x_notch)
    ax3.set_xlabel('Iteration')
    ax3.xaxis.set_major_formatter(ptick.ScalarFormatter(useMathText=True))
    ax3.ticklabel_format(style='sci',axis='x',scilimits=(0,0))

    ax3.set_ylabel('Sqrt of EigenValues of Cov.')
    ax3.set_yscale('log')
    ax3.set_ylim(1e-15,1e0)
    ax3.set_yticks([1e-15,1e-10,1e-5,1e0])

    plt.grid(which='major',color='k',linestyle='--',linewidth = 0.4,alpha = 0.5)
    plt.grid(which='minor',color='k',linestyle='--',linewidth = 0.3,alpha = 0.5)

    # sigma_diag_C vs itr
    ax4 = fig.add_subplot(224)
    for i in range(Dim) :
        ax4.plot(Cmaresult['itr'],Cmaresult['sigma_sqrt_diagC'][:,i],color = "k")

    ax4.set_xlim(0,Cmaresult['itrplot'])
    ax4.set_xticks(x_notch)
    ax4.set_xlabel('Iteration')
    ax4.xaxis.set_major_formatter(ptick.ScalarFormatter(useMathText=True))
    ax4.ticklabel_format(style='sci',axis='x',scilimits=(0,0))

    ax4.set_ylabel('Sqrt of Diagonal Elem. of Cov.')
    ax4.set_yscale('log')
    ax4.set_ylim(1e-15,1e0)
    ax4.set_yticks([1e-15,1e-10,1e-5,1e0])

    plt.grid(which='major',color='k',linestyle='--',linewidth = 0.4,alpha = 0.5)
    plt.grid(which='minor',color='k',linestyle='--',linewidth = 0.3,alpha = 0.5)

    pngfilename = dirname + 'CONV_case' + str(case_ID) + '.png'
    pdffilename = dirname + 'CONV_case' + str(case_ID) + '.pdf'

    fig.savefig(pngfilename,pad_inches=0.05) 
    # fig.savefig(pdffilename,pad_inches=0.05) 

def INFO_AROUND_OS(TIME_SHERIES_DATA, target_OS, interval, min_speed, max_speed, columns_list, OS_tmp):
    # ship_speed_average = np.zeros(len(TIME_SHERIES_DATA['SHIP_SPEED_GPS']))
    # ship_speed_average[:] = (TIME_SHERIES_DATA['SHIP_SPEED_GPS'][:] + TIME_SHERIES_DATA['SHIP_SPEED_LOG'][:]) / 2
    # main extraction
    jj_min = 0
    jj_max = 0
    init = 0 # 0:from 00:00, 1:other
    # operation situaition, 0:unknown, 1:run, 2:rest, 3:beathing, 4:unbeathing, 5:lowspeed1, 6:lowspeed2
    tt = [0]

    if OS_tmp is None:
        OS = np.zeros(len(TIME_SHERIES_DATA['SHIP_SPEED_GPS']), dtype = int)

        ## extraction of run and rest
        for i in range(len(TIME_SHERIES_DATA['TIME'])):
            if TIME_SHERIES_DATA['SHIP_SPEED_GPS'][i] < min_speed:
                if jj_min < interval:
                    OS[i - jj_min - 1:i] = 2
                    OS[i] = 2
                else:
                    OS[i] = 2
                jj_min = 0
                jj_max = 0
            elif TIME_SHERIES_DATA['SHIP_SPEED_GPS'][i] >= max_speed:
                if jj_max < interval:
                    OS[i - jj_max - 1:i] = 1
                    OS[i] = 1
                else:
                    OS[i] = 1
                jj_min = 0
                jj_max = 0
            else:
                if OS[i - max(jj_min, jj_max)-1] == 1:
                    jj_max += 1
                elif OS[i - max(jj_min, jj_max)-1] == 2:
                    jj_min += 1
        ## check the duration of rest or run by the interval
        count_1 = 0
        count_2 = 0
        SW = 0
        for i in range(len(OS)):
            if OS[i] == 0 and SW == 0:
                pass
            elif OS[i] == 1 and SW == 0:
                count_1 += 1
                SW = 1
            elif OS[i] == 1 and SW == 1:
                count_1 += 1
            elif not OS[i] == 1 and SW == 1:
                if count_1 < interval:
                    OS[i-count_1:i] = 0
                count_1 = 0
                SW = 0
            elif OS[i] == 2 and SW == 0:
                count_2 += 1
                SW = 2
            elif OS[i] == 2 and SW == 2:
                count_2 += 1
            elif not OS[i] == 2 and SW == 2:
                if count_2 < interval:
                    OS[i-count_2:i] = 0
                count_2 = 0
                SW = 0

    else:
        OS = OS_tmp

    ## classify the 4 OS, and the timing of change
    # get the timing of change OS
    for i in range(len(TIME_SHERIES_DATA['TIME'])):
        if OS[i] == OS[tt[-1]]:
            pass
        else:
            tt.append(i)
    tt.append(i)
    # classify the 4 OS
    for i in range(len(tt)-1):
        if OS[tt[i+1]] == 0:
            if OS[tt[i]] == 1 and OS[tt[i+2]] == 2:   # run to rest  → 3:beathing
                OS[tt[i+1]:tt[i+2]] = 3
            elif OS[tt[i]] == 2 and OS[tt[i+2]] == 1: # rest to run  → 4:unbeathing
                OS[tt[i+1]:tt[i+2]] = 4
            elif OS[tt[i]] == 1 and OS[tt[i+2]] == 1: # run to run   → 5:lowspeed1
                if (tt[i+2] - tt[i+1]) > interval:
                    OS[tt[i+1]:tt[i+2]] = 5
                else:
                    OS[tt[i+1]:tt[i+2]] = 1
            elif OS[tt[i]] == 2 and OS[tt[i+2]] == 2: # rest to rest → 6:lowspeed2
                if (tt[i+2] - tt[i+1]) > interval:
                    OS[tt[i+1]:tt[i+2]] = 6
                else:
                    OS[tt[i+1]:tt[i+2]] = 2
    
    ## fix the tt by the interval arrangement
    tt_renew = []
    for i in range(len(tt)):
        if i == 0:
            tt_renew.append(tt[i])
        elif not OS[tt[i]] == OS[tt[i-1]]:
            tt_renew.append(tt[i])
    tt = tt_renew

    ## determine and get info. of the target to plot
    tt_target     = []
    tt_target_end = []
    margin    = 20 # [min]
    for i in range(len(tt)-1):
        for j in range(len(target_OS)):
            if OS[tt[i]] == target_OS[j]:
                tt_target.append(tt[i])
                if tt[i+1] + margin >= tt[-1]:
                    tt_target_end.append(tt[-1])
                elif tt[i+1] + margin >= tt[i+2]:
                    tt_target_end.append(tt[i+2])
                else:
                    tt_target_end.append(tt[i+1] + margin)

    # get the rest_point
    df_rest = pd.DataFrame(columns = columns_list)
    tt_rest       = []
    tt_rest_end   = []
    Lat_rest      = []
    Long_rest     = []
    Psi_rest      = []

    target        = 2
    for i in range(len(tt)-1):
        if OS[tt[i]] == target:
            tt_rest.append(tt[i])
            tt_rest_end.append(tt[i+1])
            Lat_rest.append(np.mean(TIME_SHERIES_DATA['MS_NORTH_LATITUDE_DECIMAL'][tt[i]:tt[i+1]]))
            Long_rest.append(np.mean(TIME_SHERIES_DATA['MS_EAST_LONGITUDE_DECIMAL'][tt[i]:tt[i+1]]))
            Psi_rest.append(np.mean(TIME_SHERIES_DATA['HEAD_ANGLE_GYRO'][tt[i]:tt[i+1]]))

    for i in range(len(tt_rest)):
        df = pd.DataFrame([[
        TIME_SHERIES_DATA['TIME'][tt_rest][i],
        Lat_rest[i],
        Long_rest[i],
        tt_rest_end[i] - tt_rest[i],
        Psi_rest[i]]],
        columns = columns_list,index = None
        )
        df_rest = pd.concat([df_rest, df])

    TIME_SHERIES_DATA['OS']                 = OS
    TIME_SHERIES_DATA['tt']                 = tt
    # TIME_SHERIES_DATA['SHIP_SPEED_AVERAGE'] = ship_speed_average
    TIME_SHERIES_DATA['df_rest']            = df_rest
    TIME_SHERIES_DATA['tt_target']          = tt_target
    TIME_SHERIES_DATA['tt_target_end']      = tt_target_end




def output_Xopt_to_txt(Dim,Xopt):   
    # Output Xopt to Control_input_for_debug.txt
    f = open('Control_input_for_debug.txt','w',newline='\n')
    for i in range(Dim):
            dim_n = i + 1
            Xopt_n = Xopt['Xopt'][0,i]
            text = '{}\n'
            f.write(text.format(Xopt_n))
    f.close()

def pickle_dump(obj, path):
    with open(path, mode='wb') as f:
        pickle.dump(obj,f)

def pickle_load(path):
    with open(path, mode='rb') as f:
        data = pickle.load(f)
        return data


def INPUT_DATA2(csv_filepath, L, B):
    ## read csv file of 1day and get data, for example; LATLONG(deg) and date
    # CAUTION: raw csv data is encoded by shift-JIS, but VScode cannot show them in UI(but can read with encoding="shift-jis")

    df = pd.read_csv(csv_filepath
    , encoding='shift-JIS'
    )

    # initialize 
    datetime_first = str(df['日付'][0])         + ' ' + str(df['時刻'][0])
    datetime_last  = str(df['日付'][len(df)-1]) + ' ' + str(df['時刻'][len(df)-1])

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
    name = ['GPS方位', 'ジャイロ方位', 'GPS船速', 'ログ船速', '風向', '風速']
    for name in name:
        df[name] = pd.to_numeric(df[name],errors= 'coerce').fillna(0)
    # check the continuity of the AIS log, and interpolate loss
    # check that AIS not act at 23:59. If not, append the last log to dataframe
    if not df['時刻'][len(df)-1] == TIME[-1].strftime('%X'):
        df_last = pd.DataFrame(
            data = {
                '日付': [df['日付'][len(df)-1]],
                '時刻':[TIME[-1].strftime('%X')],
                '緯度':[df['緯度'][len(df)-1]],
                '経度':[df['経度'][len(df)-1]],
                'GPS方位':[df['GPS方位'][len(df)-1]],
                'ジャイロ方位':[df['ジャイロ方位'][len(df)-1]],
                'GPS船速':[df['GPS船速'][len(df)-1]],
                'ログ船速':[df['ログ船速'][len(df)-1]],
                '風向':[0.0],
                '風速':[0.0]
            })
        df = pd.concat([df, df_last], ignore_index = True)
    error_sw = 1 # 0: AIS act, 1: AIS not act, 2: AIS not act from 00:00
    ni  = 0
    nni = 0
    AIS_OFF = []
    for i in range(step_len):
        while True:
            date_i = int(dt.datetime.strptime(str(df['時刻'][ni]), '%H:%M:%S').strftime('%H%M%S'))
            if date_i % 100 == 0:
                break
            else:
                ni += 1
                nni += 1
        # print(date_i)
        # print(TIME[i])
        if date_i == int(TIME[i].strftime('%H%M%S')):
            if error_sw == 2:
                for j in range(i):
                    NORTH_LATITUDE_DECIMAL[j] = CONVERT_LATLONG_FROM_DM_TO_D(df['緯度'][ni])
                    EAST_LONGITUDE_DECIMAL[j] = CONVERT_LATLONG_FROM_DM_TO_D(df['経度'][ni])
                    HEAD_ANGLE_GPS[j]         = df['GPS方位'][ni]
                    HEAD_ANGLE_GYRO[j]        = df['ジャイロ方位'][ni]
                    SHIP_SPEED_GPS[j]         = df['GPS船速'][ni]
                    SHIP_SPEED_LOG[j]         = df['ログ船速'][ni]
                    WIND_DIRECTION_DEG[j]     = df['風向'][ni]
                    WIND_VELOCITY_MPS[j]      = df['風速'][ni]

            NORTH_LATITUDE_DECIMAL[i] = CONVERT_LATLONG_FROM_DM_TO_D(df['緯度'][ni])
            EAST_LONGITUDE_DECIMAL[i] = CONVERT_LATLONG_FROM_DM_TO_D(df['経度'][ni])
            HEAD_ANGLE_GPS[i]         = df['GPS方位'][ni]
            HEAD_ANGLE_GYRO[i]        = df['ジャイロ方位'][ni]
            SHIP_SPEED_GPS[i]         = df['GPS船速'][ni]
            SHIP_SPEED_LOG[i]         = df['ログ船速'][ni]
            WIND_DIRECTION_DEG[i]     = df['風向'][ni]
            WIND_VELOCITY_MPS[i]      = df['風速'][ni]
            error_sw = 0
            ni += 1
        elif i == 0 or error_sw == 2:
            error_sw = 2
        else:
            NORTH_LATITUDE_DECIMAL[i] = NORTH_LATITUDE_DECIMAL[ni-(nni+1)]
            EAST_LONGITUDE_DECIMAL[i] = EAST_LONGITUDE_DECIMAL[ni-(nni+1)]
            HEAD_ANGLE_GPS[i]         = df['GPS方位'][ni-(nni+1)]
            HEAD_ANGLE_GYRO[i]        = df['ジャイロ方位'][ni-(nni+1)]
            SHIP_SPEED_GPS[i]         = df['GPS船速'][ni-(nni+1)]
            SHIP_SPEED_LOG[i]         = df['ログ船速'][ni-(nni+1)]
            WIND_DIRECTION_DEG[i]     = df['風向'][ni-(nni+1)]
            WIND_VELOCITY_MPS[i]      = df['風速'][ni-(nni+1)]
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

    MS_NORTH_LATITUDE_DECIMAL, MS_EAST_LONGITUDE_DECIMAL = GET_MIDSHIP_LATLONG(NORTH_LATITUDE_DECIMAL, EAST_LONGITUDE_DECIMAL, HEAD_ANGLE_GYRO, L, B)

    TIME_SHERIES_DATA = {
    'TIME'                        : TIME
    , 'NORTH_LATITUDE_DECIMAL'    : NORTH_LATITUDE_DECIMAL
    , 'EAST_LONGITUDE_DECIMAL'    : EAST_LONGITUDE_DECIMAL
    , 'MS_NORTH_LATITUDE_DECIMAL' : MS_NORTH_LATITUDE_DECIMAL
    , 'MS_EAST_LONGITUDE_DECIMAL' : MS_EAST_LONGITUDE_DECIMAL
    , 'HEAD_ANGLE_GPS'            : HEAD_ANGLE_GPS
    , 'HEAD_ANGLE_GYRO'           : HEAD_ANGLE_GYRO
    , 'SHIP_SPEED_GPS'            : SHIP_SPEED_GPS
    , 'SHIP_SPEED_LOG'            : SHIP_SPEED_LOG
    , 'WIND_DIRECTION_DEG'        : WIND_DIRECTION_DEG
    , 'WIND_VELOCITY_MPS'         : WIND_VELOCITY_MPS
    , 'AIS_OFF'                   : AIS_OFF
    , 'AIS_OFF_START'             : OFF_start
    , 'AIS_OFF_END'               : OFF_end
    }

    return TIME_SHERIES_DATA


if __name__ == '__main__':
    print('Running Input.py')
    INPUT_DATA('real_traj/S20201112.csv', 103.8, 16)
    READ_SETTINGS('CMA-ES/settings/setting_y61.txt')


    for name in ['traj_test']:
        convert_to_xy(name = name)
