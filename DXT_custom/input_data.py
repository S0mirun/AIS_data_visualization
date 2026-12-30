### AISデータ（船長航跡の生データcsv）の読み込みと緯度経度の変換
# 元: Program/Input.py のうちデータ切り取り・後処理に必要な関数のみ
import os
import re
import glob
import math
import pickle
import datetime
import datetime as dt
import numpy as np
import pandas as pd

_COLS_NUM = ['GPS方位', 'ジャイロ方位', 'GPS船速', 'ログ船速', '風向', '風速']


def _date_from_filename(basename):
    """ファイル名から日付 'YYYYmmdd' を取り出す.
    例: '[431015824]S20260224.csv' -> '20260224'（9桁のMMSI等、前後に数字が続く数字列は対象外）"""
    found = None
    for s in re.findall(r'(?<!\d)(\d{8})(?!\d)', basename):
        try:
            datetime.datetime.strptime(s, '%Y%m%d')
            found = s  # 有効な日付のうち最後のもの
        except ValueError:
            pass
    return found


def list_data_files(data_dir):
    """data_dir 以下(サブフォルダ含む)の日ごとのcsvを日付順に返す.
    想定構成: <data_dir>/2026年02月/[431015824]S20260224.csv（サブフォルダの階層・名前は問わない）
    日付はファイル名中の8桁(YYYYmmdd)で判定する.
    return: files(list), date_to_index(dict, 'YYYYmmdd' -> files のindex)"""
    if not os.path.isdir(data_dir):
        raise FileNotFoundError(f'AISデータのフォルダがありません: {data_dir}')
    # 修正: glob はフォルダ名の [431022566] を「文字クラス」と解釈して一致しないため、os.walk で探す
    cand = []
    for root, _dirs, names in os.walk(data_dir):
        for n in names:
            if n.lower().endswith('.csv') and not n.startswith('._'):
                cand.append(os.path.join(root, n))
    dated = []
    for f in sorted(set(cand)):
        d = _date_from_filename(os.path.basename(f))
        if d is None:
            print(f'skip (日付をファイル名から取得できません): {f}')
            continue
        # フォルダ名が「YYYY年MM月」なら、ファイル名の年月と一致するか確認
        m = re.search(r'(\d{4})年(\d{1,2})月', os.path.basename(os.path.dirname(f)))
        if m and (int(m.group(1)), int(m.group(2))) != (int(d[:4]), int(d[4:6])):
            print(f'WARNING: フォルダの年月とファイル名の日付が一致しません: {f}')
        # 有効なデータ行(日付・時刻あり, 緯度・経度・GPS船速が ** でない)が1行もないcsvは対象外
        if len(read_raw_csv(f, usecols=['日付', '時刻'] + list(_KEY_COLS))) == 0:
            print(f'skip (有効なデータ行がありません): {f}')
            continue
        dated.append((d, f))
    if len(cand) == 0:
        raise FileNotFoundError(f'csvファイルが見つかりません: {data_dir}')
    if len(dated) == 0:
        raise FileNotFoundError(f'有効なデータを含むcsvがありません: {data_dir}')
    dated.sort()
    files = [f for _, f in dated]
    date_to_index = {d: i for i, (d, _) in enumerate(dated)}
    if len(date_to_index) != len(dated):
        raise ValueError('同じ日付のcsvが複数あります。ファイル構成を確認してください')
    return files, date_to_index


# この列のどれかが欠測(** 等)の行は「その時刻のデータなし」として除く
# → 除いた時間帯は AIS 停止と同じ扱い(直前値で補間, AIS_OFF に記録)になる
_KEY_COLS = ('緯度', '経度', 'GPS船速')


def read_raw_csv(csv_filepath, usecols=None):
    """生データcsv(cp932 = Windows の shift-JIS)を読み、次の行を除く
    - 日付・時刻が空の行(末尾の ,,,, 等)
    - 緯度・経度・GPS船速のどれかが欠測の行(例: '**°**.****’*', '***.*')"""
    df = pd.read_csv(csv_filepath, encoding='cp932', usecols=usecols, dtype=str)
    df = df.dropna(subset=['日付', '時刻'])
    df = df[(df['日付'].str.strip() != '') & (df['時刻'].str.strip() != '')]
    for c in _KEY_COLS:
        if c in df.columns:
            v = df[c].fillna('').str.strip()
            df = df[(v != '') & (~v.str.contains('*', regex=False))]
    return df.reset_index(drop=True)


def _resample_1min(df, TIME, L, B, X_gps, Y_gps, speed_source='GPS'):
    ## AISログ(不定間隔)を1分刻みの配列に整理し、欠損(AIS停止)を補間する
    step_len = len(TIME)
    NORTH_LATITUDE_DECIMAL = np.zeros(step_len)
    EAST_LONGITUDE_DECIMAL = np.zeros(step_len)
    HEAD_ANGLE_GPS         = np.zeros(step_len)
    HEAD_ANGLE_GYRO        = np.zeros(step_len)
    SHIP_SPEED_GPS         = np.zeros(step_len)
    SHIP_SPEED_LOG         = np.zeros(step_len)
    WIND_DIRECTION_DEG     = np.zeros(step_len)
    WIND_VELOCITY_MPS      = np.zeros(step_len)

    gyro_ok    = pd.to_numeric(df['ジャイロ方位'].astype(str).str.replace(r'\s+', '', regex=True), errors='coerce').notna().tolist()
    GYRO_VALID = np.zeros(step_len, dtype=bool)
    appended   = -1

    # replace string in dataframe to zero（'***.*' 等の欠測も 0。'+  0.0' のような空白は除いてから数値化）
    for name in _COLS_NUM:
        df[name] = pd.to_numeric(df[name].astype(str).str.replace(r'\s+', '', regex=True), errors='coerce').fillna(0)
    # check that AIS not act at 23:59 (last time). If not, append the last log to dataframe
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
        appended = len(df)
        gyro_ok.append(False)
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
            GYRO_VALID[i]             = gyro_ok[ni]
            error_sw = 1 if ni == appended else 0
            ni += 1
        elif i == 0 or error_sw == 2:
            error_sw = 2
        else:
            for v in (NORTH_LATITUDE_DECIMAL, EAST_LONGITUDE_DECIMAL, HEAD_ANGLE_GPS, HEAD_ANGLE_GYRO,
                      SHIP_SPEED_GPS, SHIP_SPEED_LOG, WIND_DIRECTION_DEG, WIND_VELOCITY_MPS):
                v[i] = v[i-1]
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

    MS_NORTH_LATITUDE_DECIMAL, MS_EAST_LONGITUDE_DECIMAL = GET_MIDSHIP_LATLONG(
        NORTH_LATITUDE_DECIMAL, EAST_LONGITUDE_DECIMAL, HEAD_ANGLE_GYRO, L, B, X_gps, Y_gps)

    ## 操船状況(OS)の判定に使う速度（船ごとに ships.py の speed_source で選択）
    if speed_source == 'GPS':
        SHIP_SPEED_JUDGE = SHIP_SPEED_GPS.copy()
    elif speed_source == 'LOG':
        SHIP_SPEED_JUDGE = SHIP_SPEED_LOG.copy()
    elif speed_source == 'POSITION':
        SHIP_SPEED_JUDGE = SPEED_FROM_POSITION(NORTH_LATITUDE_DECIMAL, EAST_LONGITUDE_DECIMAL, AIS_OFF_i)
    else:
        raise ValueError(f"speed_source は 'GPS', 'LOG', 'POSITION' のいずれか: {speed_source}")

    OBSERVED = np.ones(step_len, dtype=bool)
    OBSERVED[np.asarray(AIS_OFF_i, dtype=int)] = False

    return {
    'TIME'                        : TIME
    , 'NORTH_LATITUDE_DECIMAL'    : NORTH_LATITUDE_DECIMAL
    , 'EAST_LONGITUDE_DECIMAL'    : EAST_LONGITUDE_DECIMAL
    , 'MS_NORTH_LATITUDE_DECIMAL' : MS_NORTH_LATITUDE_DECIMAL
    , 'MS_EAST_LONGITUDE_DECIMAL' : MS_EAST_LONGITUDE_DECIMAL
    , 'HEAD_ANGLE_GPS'            : HEAD_ANGLE_GPS
    , 'HEAD_ANGLE_GYRO'           : HEAD_ANGLE_GYRO
    , 'SHIP_SPEED_GPS'            : SHIP_SPEED_GPS
    , 'SHIP_SPEED_LOG'            : SHIP_SPEED_LOG
    , 'SHIP_SPEED_JUDGE'          : SHIP_SPEED_JUDGE
    , 'WIND_DIRECTION_DEG'        : WIND_DIRECTION_DEG
    , 'WIND_VELOCITY_MPS'         : WIND_VELOCITY_MPS
    , 'AIS_OFF'                   : AIS_OFF
    , 'AIS_OFF_START'             : OFF_start
    , 'AIS_OFF_END'               : OFF_end
    , 'AIS_OFF_i'                 : AIS_OFF_i
    , 'OBSERVED'                  : OBSERVED
    , 'GYRO_VALID'                : GYRO_VALID & OBSERVED
    }


def SPEED_FROM_POSITION(lat, lon, off_i):
    """1分ごとの緯度経度(GPSアンテナ位置)から対地速力[knot]を求める.
    AIS停止中(off_i: 位置を直前値で保持した分)をまたぐ区間は使わず、前後の値で埋める.
    各分の速力は前後2区間(i-1→i, i→i+1)の平均（GPS位置のばらつきを抑えるため）"""
    n = len(lat)
    valid = np.ones(n, dtype=bool)
    valid[np.asarray(off_i, dtype=int)] = False
    m_per_deg = 6371000.0 * np.pi / 180.0
    dlat = np.diff(lat) * m_per_deg
    dlon = np.diff(lon) * m_per_deg * np.cos(np.deg2rad((lat[1:] + lat[:-1]) / 2))
    seg = np.hypot(dlat, dlon) / 60.0 / (1852.0 / 3600.0)        # [knot], 区間 i→i+1
    seg[~(valid[1:] & valid[:-1])] = np.nan
    both = np.vstack([np.r_[np.nan, seg], np.r_[seg, np.nan]])   # 区間 i-1→i, i→i+1
    with np.errstate(all='ignore'):
        cnt = np.sum(~np.isnan(both), axis=0)
        spd = np.where(cnt > 0, np.nansum(both, axis=0) / np.maximum(cnt, 1), np.nan)
    # 計算できない分(AIS停止中など)は直前の値、先頭は最初の値で埋める（元のGPS船速の補間と同じ考え方）
    spd = pd.Series(spd).ffill().bfill().fillna(0.0).to_numpy()
    return spd


def INPUT_DATA(csv_filepath, L, B, X_gps, Y_gps, speed_source='GPS'):
    ## 1日分の生データcsv(shift-JIS)を読み、00:00-23:59 の1分刻みデータにする（DXT.py 用）
    df = read_raw_csv(csv_filepath)
    DATE = dt.datetime.strptime(str(df['日付'][0]), '%Y/%m/%d')
    TIME = pd.date_range(
        start = DATE
        , end = DATE + datetime.timedelta(days=1) - datetime.timedelta(minutes=1)
        , freq = '1min'
    )
    return _resample_1min(df, TIME, L, B, X_gps, Y_gps, speed_source)


def INPUT_DATA2(csv_filepath, L, B, X_gps, Y_gps, speed_source='GPS'):
    ## DXT.py で切り出したcsvを読み、先頭-末尾時刻の1分刻みデータにする（後処理スクリプト用）
    df = read_raw_csv(csv_filepath)
    datetime_first = str(df['日付'][0])         + ' ' + str(df['時刻'][0])
    datetime_last  = str(df['日付'][len(df)-1]) + ' ' + str(df['時刻'][len(df)-1])
    TIME = pd.date_range(
        start = dt.datetime.strptime(datetime_first, '%Y/%m/%d %H:%M:%S')
        , end = dt.datetime.strptime(datetime_last , '%Y/%m/%d %H:%M:%S')
        , freq = '1min'
    )
    return _resample_1min(df, TIME, L, B, X_gps, Y_gps, speed_source)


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
    # "34°34.5678’N" -> 34.576...  N = +. S = - and E = +, W = -
    deg = float(string.split("°")[0])
    min = float(str(string.split("°")[1]).split("’")[0]) / 60
    direction = str(str(string.split("°")[1]).split(".")[1]).split("’")[1]
    if direction == 'N' or direction == 'E':
        direction_sign = 1
    elif direction == 'S' or direction == 'W':
        direction_sign = -1
    else:
        raise ValueError(f'緯度経度の方位(N/S/E/W)を読み取れません: {string}')
    return (deg + min) * direction_sign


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
    return str(deg) + "°" + str(min).ljust(7, '0') + "’" + direction


def READ_LATLONG(csv_filepath):
    df = pd.read_csv(csv_filepath, header = None, names = ['EAST_LONGITUDE', 'NORTH_LATITUDE', 'dummy'])
    return df['EAST_LONGITUDE'], df['NORTH_LATITUDE']


def GET_MIDSHIP_LATLONG(lat, long, psi, L, B, X_gps, Y_gps):
    ## GPSアンテナ位置の緯度経度を船体中央の緯度経度に変換する
    # X_gps: distance from port-side[m], Y_gps: distance from stern[m]（船ごとに ships.py で設定）
    ms_lat  = np.empty(len(lat))
    ms_long = np.empty(len(lat))
    ms_lat[:]  = - ((B/2) - X_gps ) * np.cos(np.deg2rad(90 - psi[:])) + ((L/2) - Y_gps) * np.sin(np.deg2rad(90 - psi[:]))
    ms_long[:] =   ((B/2) - X_gps ) * np.sin(np.deg2rad(90 - psi[:])) + ((L/2) - Y_gps) * np.cos(np.deg2rad(90 - psi[:]))
    ms_lat[:]  = lat[:]  + (ms_lat[:]  * 360 / (40000 * 1000))
    ms_long[:] = long[:] + (ms_long[:] * 360 / (40000 * 1000 * np.cos(np.deg2rad(ms_lat[:]))))
    return ms_lat, ms_long


def pickle_dump(obj, path):
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, mode='wb') as f:
        pickle.dump(obj, f)


def pickle_load(path):
    with open(path, mode='rb') as f:
        return pickle.load(f)
