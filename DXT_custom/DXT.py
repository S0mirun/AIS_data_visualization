# data extraction from the trajectory for berthing, unberthing, etc
# 元: Program/DXT.py をデータ切り取り部分のみに整理したもの
#   対象船舶   : config.py の SHIP_NAME（諸元は ships.py）
#   入力       : raw_datas/captain/<船のフォルダ>/**/*.csv（日ごと, shift-JIS, ファイル名に YYYYmmdd を含む）
#   地図       : raw_datas/terrain（国土数値情報 C23 海岸線をポリゴン化した陸地データ, terrain.py で描画）
#   出力       : DXT_custom と同じ階層の output/<船名>/{cache, csv, traj, movie, overview}
# 実行: conda activate mypython2 && python DXT.py
import os
import shutil
import datetime
import numpy as np
import pandas as pd
import tqdm
import matplotlib
matplotlib.use('Agg')  # 画面表示なしでファイル出力のみ
import matplotlib.pyplot as plt

plt.rcParams['font.family']       = 'Times New Roman'
plt.rcParams['xtick.direction']   = 'in'
plt.rcParams['ytick.direction']   = 'in'
plt.rcParams['xtick.major.width'] = 1.0
plt.rcParams['ytick.major.width'] = 1.0
plt.rcParams['mathtext.fontset']  = 'stix'
plt.rcParams['font.size']         = 15
plt.rcParams['axes.linewidth']    = 1.0
plt.rcParams["legend.framealpha"] = 1.0

from config import SHIP_NAME, ship_status, DATA_DIR, CACHE_DIR, CSV_DIR, TRAJ_DIR, MOVIE_DIR, OVERVIEW_DIR
from input_data import INPUT_DATA, list_data_files, pickle_dump, pickle_load
from os_judge import INFO_AROUND_OS, CONNECT, JUDGE_OS, OS_list
from output import OUTPUT_MOVIE, OUTPUT_CSV, OUTPUT_TRAJ, OUTPUT_OVERVIEW
from ports import *

### switch the output mode
ALL_FILE_READ = 0 # read initial csv to get the target files 0:ON, 1:OFF（OFF時は output/<船名>/cache から読込）
MOVIE_SW      = 1 # show movies of each day's selected OS    0:ON, 1:OFF
CSV_SW        = 1 # show csv files of each day's selected OS 0:ON, 1:OFF
TRAJ_SW       = 1 # plot trajectories of each day            0:ON, 1:OFF
OVERVIEW_SW   = 0 # plot all days' trajectory in a figure    0:ON, 1:OFF

CHECK_CONTINUITY = True # True: 日付が連続していないcsv同士は連結しない

focused_port = [
    # overall,
    # Chiba_bay,
    # Chiba_bay.port1,
    # Chiba_bay.port1A,
    # Chiba_bay.port1B,
    # Chiba_bay.port1C,
    # Chiba_bay.port1D,
    # Chiba_bay.port1E,
    # Chiba_bay.port1F,
    # Chiba_bay.port2,
    # Chiba_bay.port2A,
    # Chiba_bay.port2B,
    # Chiba_bay.port2C,
    # Chiba_bay.port2D,
    # Chiba_bay.port3,
    # Sakai_bay,
    # Sakai_bay.port1,
    # Sakai_bay.port1ABC,
    # Sakai_bay.port1A,
    # Sakai_bay.port1B,
    # Sakai_bay.port1C,
    # Yokkaichi_bay,
    # Yokkaichi_bay.port1,
    # Yokkaichi_bay.port1A,
    # Yokkaichi_bay.port1B,
    # Yokkaichi_bay.port1C,
    # Yokkaichi_bay.port1D,
    # Yokkaichi_bay.port1E,
    # Yokkaichi_bay.port2,
    # Yokkaichi_bay.port2A,
    # Yokkaichi_bay.port2B,
    # Yokkaichi_bay.port2C,
    # Sakaide_bay,
    # Sakaide_bay.port1,
    # Uno_bay,
    # Hachinohe_bay,
    # Onahama_bay,
    # Shimokita_bay,
    # Kisarazu_bay,
    # Hakodate_bay,
    # Hakodate_bay.port1,
    # Kansai_bay,
    # Kansai_bay.port1,
    # Kansai_bay.port1ABC,
    # Kansai_bay.port1A,
    # Kansai_bay.port1B,
    # Kansai_bay.port1C,
    # Kashima_bay,
    # Kashima_bay.port1,
    # Kamogawa_bay,
    # Aomori_bay,
    # Choshi_bay,
    # Kujukuri_bay,
    # Kanazawa_bay,
    # Akita_bay,
    # Hannan_bay,
    # Akashi_bay,
    # Kamaishi_bay,
    # Erimo_bay,
    # Shimizu_bay,
    # Wakayama_bay,
    # Kanmon_bay,
    # Takamatsu_bay,
    # Tomakomai_bay,
    # Shimoda_bay,
    # Mizushima_bay,
    # Hitachi_bay,
    # Ishinomaki_bay,
    # Chita_bay,
    # Onomichi_bay,
    # Takehara_bay,
    # Otaru_bay,
    # Noshiro_bay,
    # Yokohama_bay,
    # Kinkasan_bay,
    # Matsumae_bay,
    # Futaba_bay,
    # Esashi_bay,
    # Izuoshima_bay,
    # Shirahama_bay,
    # Miyako_bay,
    # Kure_bay,
    # Kobe_bay,
    # Kobe_bay.port1,
    # Senzaki_bay,
    # Tokyo_bay,
    # Kushimoto_bay,
    # Hamada_bay,
    # Soma_bay,
    # Kushiro_bay,
    # Owase_bay,
    # Oita_bay,
    # Omaezaki_bay,
    # Fukuyama_bay,
    # Naoetsu_bay,
    # Izumo_bay,
    # Awaji_bay,
    # Yokosuka_bay,
    # Misawa_bay,
    # Naruto_bay,
    # Ube_bay,
    # Ofunato_bay,
    # Sendai_bay,
    # Kesennuma_bay,
    # Himeji_bay,
    # Kashiwazaki_bay,
    # Matsuyama_bay,
    # Yaizu_bay,
    # Toba_bay,
    # Kuji_bay,
    # Hamamatsu_bay,
    # Setana_bay,
    # Imabari_bay,
    # Shikokuchuo_bay,
    # Okushiri_bay,
    # Sakaiminato_bay,
    # Mikawa_bay,
    # Hagi_bay,
    # Shodoshima_bay,
    # Kagoshima_bay,
    # Osumi_bay,
    # Nagoya_bay,
    # Niigata_bay,
    # Ajigasawa_bay,
]
focused_port = [overall] + BAY_LIST + PORT_LIST

### parameters
columns_list = ['date', 'Latitude', 'Longitude', 'time[min]', 'Psi[rad]']
interval       = 10     # [min] lower limit to judge that the ship OS rest and run
min_speed      = 0.5    # [knot]
max_speed      = 10     # [knot]
target_OS      = [3, 6] # beathing, lowspeed2
print_interval = 1      # [min]
print_FPS      = 10 / print_interval
upper_limit    = 120    # [min]
margin         = 20     # [min]

cm = plt.get_cmap('Reds')  # 修正: plt.cm.get_cmap は matplotlib 3.9 で削除済み

### target files
files, date_to_index = list_data_files(DATA_DIR)
file_dates = [datetime.datetime.strptime(d, '%Y%m%d').date() for d in sorted(date_to_index, key=date_to_index.get)]
print(f'ship: {SHIP_NAME} / {len(files)} files ({file_dates[0]} - {file_dates[-1]}) / speed for OS judge: {ship_status.speed_source}')


def load_day(path):
    return INPUT_DATA(path, ship_status.Lpp, ship_status.B, ship_status.X_gps, ship_status.Y_gps, ship_status.speed_source)


def info(TSD):
    INFO_AROUND_OS(TSD, target_OS, interval, min_speed, max_speed, columns_list, None)


def is_continuous(i_from, i_to):
    ## files[i_from] と files[i_to] の日付が、index の差どおり連続しているか
    if not CHECK_CONTINUITY:
        return True
    return (file_dates[i_to] - file_dates[i_from]).days == (i_to - i_from)


cache_rest  = os.path.join(CACHE_DIR, 'df_rest_all.pickle')
cache_files = os.path.join(CACHE_DIR, 'files.pickle')

### main loop: get rest points of all days
if ALL_FILE_READ == 0:
    rest_list = []  # 日ごとの停泊点（最後にまとめて concat）
    for i in tqdm.tqdm(range(len(files))):
        ## input the day's data from csv
        TIME_SHERIES_DATA_REAL = load_day(files[i])
        info(TIME_SHERIES_DATA_REAL)
        if ((TIME_SHERIES_DATA_REAL['OS'][-1] == 0) or (TIME_SHERIES_DATA_REAL['OS'][-1] == 2)) and not (i == len(files) - 1):
            j = 1
            while True:
                if not is_continuous(i + j - 1, i + j):
                    break
                TIME_SHERIES_DATA_NEXT = load_day(files[i+j])
                info(TIME_SHERIES_DATA_NEXT)
                TIME_SHERIES_DATA_REAL = CONNECT(TIME_SHERIES_DATA_REAL, TIME_SHERIES_DATA_NEXT)
                if i + j == len(files) - 1:
                    break
                if np.any(TIME_SHERIES_DATA_NEXT['OS'] != 2): # the next day is not all rest
                    break
                j += 1

        ## read the data to analyse about the operation situation
        info(TIME_SHERIES_DATA_REAL)
        if len(TIME_SHERIES_DATA_REAL['df_rest']) > 0:
            rest_list.append(TIME_SHERIES_DATA_REAL['df_rest'])

    # 修正: 空のDataFrameとの concat を避ける（pandas 2.x の FutureWarning 対策）
    df_rest_all = pd.concat(rest_list) if rest_list else pd.DataFrame(columns = columns_list)
    df_rest_all.drop_duplicates(subset = 'date', keep = 'last', inplace = True)
    df_rest_all.reset_index(drop = True, inplace = True)

    ## drop the rest points at 00:00 that are the continuation of the previous day's rest
    drop_index = []
    for i in range(len(df_rest_all)):
        list_tmp = []
        date_tmp = df_rest_all.iloc[i,0] + datetime.timedelta(minutes = int(df_rest_all.iloc[i,3]))
        if date_tmp.date() > df_rest_all.iloc[i,0].date():
            k = 1
            while True:
                datetime_tmp = datetime.datetime(df_rest_all.iloc[i,0].year,  df_rest_all.iloc[i,0].month, df_rest_all.iloc[i,0].day, 00,00) + datetime.timedelta(days = k)
                if datetime_tmp > date_tmp:
                    break
                else:
                    list_tmp.append(datetime_tmp)
                    k += 1
        for j in range(len(list_tmp)):
            for k in range(len(df_rest_all)):
                if df_rest_all.iloc[k,0] == list_tmp[j]:
                    drop_index.append(k)

    df_rest_all.drop(drop_index, inplace = True)
    df_rest_all.reset_index(drop = True, inplace = True)

    pickle_dump(df_rest_all, cache_rest)
    pickle_dump(files, cache_files)
    df_rest_all.to_csv(os.path.join(CACHE_DIR, 'df_rest_all.csv'), index = None)  # 確認用
    print('rest points: ' + str(len(df_rest_all)))
else: # load
    df_rest_all = pickle_load(cache_rest)
    if os.path.exists(cache_files) and pickle_load(cache_files) != files:
        print('WARNING: キャッシュ作成時と入力csvの構成が異なります。ALL_FILE_READ = 0 で再作成してください')
    print('rest points: ' + str(len(df_rest_all)))

### output traj
if TRAJ_SW == 0:
    os.makedirs(TRAJ_DIR, exist_ok=True)
    OS_tmp = None
    for i in tqdm.tqdm(range(len(files))):
        filename_traj = os.path.join(TRAJ_DIR, os.path.splitext(os.path.basename(files[i]))[0] + '_traj.png')
        TIME_SHERIES_DATA_REAL = load_day(files[i])
        INFO_AROUND_OS(TIME_SHERIES_DATA_REAL, target_OS, interval, min_speed, max_speed, columns_list, OS_tmp)
        OS_tmp = None
        if TIME_SHERIES_DATA_REAL['OS'][-1] == 0 and not (i == len(files) - 1) and is_continuous(i, i + 1):
            j = 1
            while True:
                TIME_SHERIES_DATA_NEXT = load_day(files[i+j])
                info(TIME_SHERIES_DATA_NEXT)
                if i + j == len(files) - 1 or not is_continuous(i + j, i + j + 1):
                    break
                if np.amax(TIME_SHERIES_DATA_NEXT['OS']) == 0: # the case that next day's OS is always 0: unknown
                    j += 1
                else:
                    break

            JUDGE_OS(TIME_SHERIES_DATA_REAL['OS'], TIME_SHERIES_DATA_NEXT['OS'], interval)
            OS_tmp = TIME_SHERIES_DATA_NEXT['OS'][:] if j == 1 else None

        OUTPUT_TRAJ(TIME_SHERIES_DATA_REAL, TIME_SHERIES_DATA_REAL['df_rest'], filename_traj)

## plot the rest points and trajectory of all date in target files to ONE figure
if OVERVIEW_SW == 0:
    ### classify the trajectory to each ports by the restpoint latlong
    for port in focused_port:
        port.target_files = []
        if port == overall:
            port.target_files = list(files)
        else:
            for i in range(len(df_rest_all['date'])):
                if (port.minY_lat <= df_rest_all.iloc[i,1] <= port.maxY_lat) and (port.minY_long <= df_rest_all.iloc[i,2] <= port.maxY_long):
                    key = df_rest_all.iloc[i,0].strftime('%Y%m%d')
                    if key in date_to_index and files[date_to_index[key]] not in port.target_files:
                        port.target_files.append(files[date_to_index[key]])
    for port in focused_port:
        OUTPUT_OVERVIEW(port, ship_status, df_rest_all, upper_limit, cm, max_speed,
                        os.path.join(OVERVIEW_DIR, 'overview_' + port.name.strip('_') + '.png'))

### output of csv and mp4
if CSV_SW == 0 or MOVIE_SW == 0:
    ## initialize
    for port in focused_port:
        port.plot_count = 0
    n_skip = {2: 0, 3: 0}
    ## loop by df_rest_all
    for i in tqdm.tqdm(range(len(df_rest_all))):
        rest_time = df_rest_all.iloc[i, 0]
        rest_len  = int(df_rest_all.iloc[i, 3])
        date_key  = rest_time.strftime('%Y%m%d')
        if date_key not in date_to_index:
            print('skip: no csv for ' + date_key)
            continue
        file_i = date_to_index[date_key]
        ## input the day's data from csv
        TIME_SHERIES_DATA_REAL = load_day(files[file_i])
        info(TIME_SHERIES_DATA_REAL)
        ## check the OS just before the rest point
        break_sw = 0 #0: no break, 1: break by right classification, 2: break by the continuity of files, 3: break by exception
        k = 1
        while break_sw == 0:
            hit = np.flatnonzero(TIME_SHERIES_DATA_REAL['TIME'] == rest_time)
            if len(hit) == 0:
                break_sw = 3
                break
            time_i = int(hit[0])
            if time_i == 0:
                break_sw = 2
            elif TIME_SHERIES_DATA_REAL['OS'][time_i-1] == 3 or TIME_SHERIES_DATA_REAL['OS'][time_i-1] == 6:
                break_sw = 1
            elif TIME_SHERIES_DATA_REAL['OS'][time_i-1] == 0:
                # the OS before the rest is unknown: connect the previous day and judge again
                if file_i - k < 0 or not is_continuous(file_i - k, file_i - k + 1):
                    break_sw = 2
                else:
                    TIME_SHERIES_DATA_LAST = load_day(files[file_i-k])
                    info(TIME_SHERIES_DATA_LAST)
                    TIME_SHERIES_DATA_REAL = CONNECT(TIME_SHERIES_DATA_LAST, TIME_SHERIES_DATA_REAL)
                    info(TIME_SHERIES_DATA_REAL)
                    k += 1
            else:
                break_sw = 3

        if break_sw == 1:
            day_end = datetime.datetime(rest_time.year, rest_time.month, rest_time.day, 23, 59)
            if rest_time + datetime.timedelta(minutes = rest_len) > day_end:
                # the rest continues to the next day
                if file_i < len(files) - 1 and is_continuous(file_i, file_i + 1):
                    TIME_SHERIES_DATA_NEXT = load_day(files[file_i+1])
                    info(TIME_SHERIES_DATA_NEXT)
                    TIME_SHERIES_DATA_REAL = CONNECT(TIME_SHERIES_DATA_REAL, TIME_SHERIES_DATA_NEXT)
                    info(TIME_SHERIES_DATA_REAL)
                    to_end = False
                else:
                    to_end = True
            else:
                to_end = False

            tt = TIME_SHERIES_DATA_REAL['tt']
            if time_i not in tt:
                n_skip[3] += 1
                continue
            pos = tt.index(time_i)
            tt_target_start = tt[pos-1]
            if to_end:
                tt_target_end = len(TIME_SHERIES_DATA_REAL['TIME'])
            elif rest_len >= margin:
                tt_target_end = time_i + margin
            else:
                tt_target_end = tt[pos+1] if pos + 1 < len(tt) else len(TIME_SHERIES_DATA_REAL['TIME'])
            tt_target_end = min(tt_target_end, len(TIME_SHERIES_DATA_REAL['TIME']))

            os_name = OS_list[TIME_SHERIES_DATA_REAL['OS'][time_i-1]]
            for port in focused_port:
                if (port.minY_lat <= df_rest_all.iloc[i,1] <= port.maxY_lat) and (port.minY_long <= df_rest_all.iloc[i,2] <= port.maxY_long):
                    port.plot_count += 1
                    basename = rest_time.strftime('%Y%m%d_%H%M') + '_' + port.name.strip('_') + '_' + os_name  # 日付_時刻_港名_操船状況
                    if CSV_SW == 0:
                        os.makedirs(os.path.join(CSV_DIR, port.name), exist_ok=True)
                        filename_csv = os.path.join(CSV_DIR, port.name, basename + '.csv')
                        OUTPUT_CSV(TIME_SHERIES_DATA_REAL, filename_csv, tt_target_start, tt_target_end)
                    if MOVIE_SW == 0:
                        img_outdir = os.path.join(MOVIE_DIR, '_tmp_img', basename)
                        os.makedirs(img_outdir, exist_ok=True)
                        os.makedirs(os.path.join(MOVIE_DIR, port.name), exist_ok=True)
                        filename_mp4 = os.path.join(MOVIE_DIR, port.name, basename + '.mp4')
                        OUTPUT_MOVIE(TIME_SHERIES_DATA_REAL, ship_status.shape, img_outdir, print_interval, print_FPS, filename_mp4, 0, tt_target_start, tt_target_end)
                        shutil.rmtree(img_outdir)
        else:
            n_skip[break_sw] += 1

    if MOVIE_SW == 0 and os.path.isdir(os.path.join(MOVIE_DIR, '_tmp_img')):
        shutil.rmtree(os.path.join(MOVIE_DIR, '_tmp_img'))
    for port in focused_port:
        print('Output: '+ str(port.plot_count) + ' in ' + str(len(df_rest_all)) + ' rest points in the case of ' + port.name)
    print('skipped: ' + str(n_skip[2]) + ' (continuity of files), ' + str(n_skip[3]) + ' (exception)')
