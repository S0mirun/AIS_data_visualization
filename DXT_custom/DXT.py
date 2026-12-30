import os
import shutil
import datetime
import tqdm
import matplotlib
matplotlib.use('Agg')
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

import config
from config import (SHIP_NAME, ship_status, DATA_DIR, CACHE_DIR, OUT_DIR, CSV_DIR, AMBIGUOUS_DIR, STOP_MAP_DIR,
                    TRAJ_DIR, MOVIE_DIR, OVERVIEW_DIR)
from input_data import INPUT_DATA, list_data_files, pickle_dump, pickle_load
from os_judge import JUDGE_MOTION
from output import OUTPUT_MOVIE, OUTPUT_CSV, OUTPUT_TRAJ, OUTPUT_OVERVIEW
from stop_classification import CoastIndex, cluster_stops
from stop_plot import OUTPUT_STOP_MAP
from timeline import BUILD_TIMELINE, FINGERPRINT, SLICE
from voyage_extraction import ANALYZE, REST_TABLE, STOP_TABLE, VOYAGE_TABLE
from ports import *

### switch the output mode
ALL_FILE_READ = 0 # read initial csv to get the target files 0:ON, 1:OFF（OFF時は cache から読込）
MOVIE_SW      = 1 # show movies of each day's selected OS    0:ON, 1:OFF
CSV_SW        = 1 # show csv files of each day's selected OS 0:ON, 1:OFF
TRAJ_SW       = 1 # plot trajectories of each day            0:ON, 1:OFF
OVERVIEW_SW   = 0 # plot all days' trajectory in a figure    0:ON, 1:OFF
STOP_MAP_SW   = 0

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
focused_port = [overall] + BAY_LIST + AREA_LIST

### parameters
max_speed      = 10
print_interval = 1
print_FPS      = 10 / print_interval
upper_limit    = 120

cm = plt.get_cmap('Reds')


def in_port(port, lat, lon):
    return (port.minY_lat <= lat <= port.maxY_lat) and (port.minY_long <= lon <= port.maxY_long)


def smallest_port_name(ports, lat, lon):
    hit = [p for p in ports if in_port(p, lat, lon)]
    if not hit:
        return ''
    return min(hit, key = lambda p: (p.maxY_lat - p.minY_lat) * (p.maxY_long - p.minY_long)).name


def load_day(path):
    return INPUT_DATA(path, ship_status.Lpp, ship_status.B, ship_status.X_gps, ship_status.Y_gps, ship_status.speed_source)


def load_timeline(files, file_dates):
    cache = os.path.join(CACHE_DIR, 'timeline.pickle')
    fingerprint = FINGERPRINT(files, ship_status)
    if ALL_FILE_READ == 1 and os.path.exists(cache):
        saved = pickle_load(cache)
        if saved['fingerprint'] == fingerprint:
            return saved['timeline']
        print('キャッシュ作成時と入力csvまたは船の設定が異なるため、読み直します')
    timeline = BUILD_TIMELINE(tqdm.tqdm(files), file_dates, load_day)
    pickle_dump({'fingerprint': fingerprint, 'timeline': timeline}, cache)
    return timeline


def output_voyage(timeline, voyage):
    first = voyage.start // 1440 * 1440
    last  = min((voyage.end // 1440 + 1) * 1440, len(timeline['TIME']))
    data  = SLICE(timeline, first, last)
    t_start, t_end = voyage.start - first, voyage.end - first + 1
    root = CSV_DIR if voyage.confirmed else AMBIGUOUS_DIR
    for port in focused_port:
        if not in_port(port, voyage.berth.lat, voyage.berth.lon):
            continue
        port.plot_count += 1
        basename = timeline['TIME'][voyage.berthing].strftime('%Y%m%d_%H%M') + '_' + port.name.strip('_') + '_beathing'
        if CSV_SW == 0:
            os.makedirs(os.path.join(root, port.name), exist_ok=True)
            filename_csv = os.path.join(root, port.name, basename + '.csv')
            OUTPUT_CSV(data, filename_csv, t_start, t_end)
            voyage.files.append(os.path.relpath(filename_csv, OUT_DIR))
        if MOVIE_SW == 0:
            img_outdir = os.path.join(MOVIE_DIR, '_tmp_img', basename)
            movie_dir  = os.path.join(MOVIE_DIR, port.name if voyage.confirmed else os.path.join('_ambiguous', port.name))
            os.makedirs(img_outdir, exist_ok=True)
            os.makedirs(movie_dir, exist_ok=True)
            OUTPUT_MOVIE(data, ship_status.shape, img_outdir, print_interval, print_FPS,
                         os.path.join(movie_dir, basename + '.mp4'), 0, t_start, t_end)
            shutil.rmtree(img_outdir)


def main():
    files, date_to_index = list_data_files(DATA_DIR)
    file_dates = [datetime.datetime.strptime(d, '%Y%m%d').date() for d in sorted(date_to_index, key=date_to_index.get)]
    print(f'ship: {SHIP_NAME} / {len(files)} files ({file_dates[0]} - {file_dates[-1]}) / speed for judge: {ship_status.speed_source}')

    timeline = load_timeline(files, file_dates)
    events, voyages = ANALYZE(timeline, config, ship_status, CoastIndex())
    if config.CLUSTERING_ENABLED:
        cluster_stops(events, config)
    timeline['OS'] = JUDGE_MOTION(timeline, events, voyages, max_speed)

    df_rest_all = REST_TABLE(timeline, events)
    pickle_dump(df_rest_all, os.path.join(CACHE_DIR, 'df_rest_all.pickle'))
    pickle_dump(files, os.path.join(CACHE_DIR, 'files.pickle'))
    df_rest_all.to_csv(os.path.join(CACHE_DIR, 'df_rest_all.csv'), index = None)
    print('rest points: ' + str(len(df_rest_all)))

    for port in focused_port:
        port.plot_count = 0
    if CSV_SW == 0 or MOVIE_SW == 0:
        for voyage in tqdm.tqdm(voyages):
            output_voyage(timeline, voyage)
        for port in focused_port:
            if port.plot_count > 0:
                print('Output: ' + str(port.plot_count) + ' voyages in the case of ' + port.name)

    df_stops = STOP_TABLE(timeline, events, SHIP_NAME, lambda lat, lon: smallest_port_name(PORT_LIST, lat, lon))
    df_stops.to_csv(os.path.join(OUT_DIR, 'stop_events.csv'), index = None, encoding = 'utf-8-sig')
    df_voyages = VOYAGE_TABLE(timeline, voyages, SHIP_NAME, lambda lat, lon: smallest_port_name(BAY_LIST + AREA_LIST, lat, lon))
    df_voyages.to_csv(os.path.join(OUT_DIR, 'voyage_events.csv'), index = None, encoding = 'utf-8-sig')
    print(df_stops['stop_type'].value_counts().to_string())
    print(df_voyages.groupby(['confidence', 'voyage_type']).size().to_string())

    if STOP_MAP_SW == 0:
        os.makedirs(STOP_MAP_DIR, exist_ok=True)
        for port in focused_port:
            inside = [in_port(port, lat, lon) for lat, lon in zip(df_stops['latitude'], df_stops['longitude'])]
            if any(inside):
                OUTPUT_STOP_MAP(df_stops[inside], port, os.path.join(STOP_MAP_DIR, 'stops_' + port.name.strip('_') + '.png'))

    if TRAJ_SW == 0:
        os.makedirs(TRAJ_DIR, exist_ok=True)
        for file, date in zip(tqdm.tqdm(files), file_dates):
            first = (date - file_dates[0]).days * 1440
            day   = SLICE(timeline, first, first + 1440)
            rest  = df_rest_all[(df_rest_all['date'] >= day['TIME'][0]) & (df_rest_all['date'] <= day['TIME'][-1])]
            OUTPUT_TRAJ(day, rest, os.path.join(TRAJ_DIR, os.path.splitext(os.path.basename(file))[0] + '_traj.png'))

    if OVERVIEW_SW == 0:
        for port in focused_port:
            if port == overall:
                port.target_files = list(files)
            else:
                keys = [d.strftime('%Y%m%d') for d, lat, lon in zip(df_rest_all['date'], df_rest_all['Latitude'], df_rest_all['Longitude'])
                        if in_port(port, lat, lon)]
                port.target_files = [files[date_to_index[k]] for k in dict.fromkeys(keys) if k in date_to_index]
        for port in focused_port:
            OUTPUT_OVERVIEW(port, ship_status, df_rest_all, upper_limit, cm, max_speed,
                            os.path.join(OVERVIEW_DIR, 'overview_' + port.name.strip('_') + '.png'))


if __name__ == '__main__':
    main()
