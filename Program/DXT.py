# data extraction from the trajectory for berthing, unberthing, etc
# details are written in ***.md
import numpy as np
import pandas as pd
import shutil
import os
import glob
import tqdm
from pathlib import Path
import matplotlib.pyplot as plt
import datetime
import matplotlib.cm as cm


plt.rcParams['font.family']       = 'Times New Roman'
plt.rcParams['xtick.direction']   = 'in'
plt.rcParams['ytick.direction']   = 'in'
plt.rcParams['xtick.major.width'] = 1.0
plt.rcParams['ytick.major.width'] = 1.0
plt.rcParams['mathtext.fontset']  = 'stix'
plt.rcParams['font.size']         = 15
plt.rcParams['axes.linewidth']    = 1.0
plt.rcParams["legend.framealpha"] = 1.0

from Input import INPUT_DATA, READ_LATLONG, INFO_AROUND_OS, pickle_dump, pickle_load
from Output import OUTPUT_MOVIE, OUTPUT_CSV, OUTPUT_TRAJ, OUTPUT_OVERVIEW
from subroutine import overall, sakai_bay, yokkaichi_bay, Tokyo_bay, else_bay, map_chip, OS_list, ship_status, CONNECT, JUDGE_OS

### switch the output mode
ALL_FILE_READ = 1 # read initial csv to get the target files 0:ON, 1:OFF
MOVIE_SW      = 1 # show movies of each day's selected OS    0:ON, 1:OFF
CSV_SW        = 0 # show csv files of eaac day's selected OS 0:0N, 1:OFF
TRAJ_SW       = 1 # plot trajectories of each day            0:0N, 1:OFF
OVERVIEW_SW   = 1 # plot all days' trajectory in a figure    0:ON, 1:OFF

focused_port = [
    # overall,
    # sakai_bay,
    # sakai_bay.port1,
    # sakai_bay.port1A,
    # sakai_bay.port1B,
    # sakai_bay.port1C,
    # sakai_bay.port2,
    # sakai_bay.port3,
    # sakai_bay.port3ABC,
    # sakai_bay.port3A,
    # sakai_bay.port3B,
    # sakai_bay.port3C,
    # yokkaichi_bay,
    # yokkaichi_bay.port1,
    # yokkaichi_bay.port1A,
    # yokkaichi_bay.port1B,
    # yokkaichi_bay.port1C,
    # yokkaichi_bay.port1D,
    # yokkaichi_bay.port1E,
    # yokkaichi_bay.port2,
    # yokkaichi_bay.port2A,
    # yokkaichi_bay.port2B,
    # yokkaichi_bay.port2C,
    # Tokyo_bay,
    # Tokyo_bay.port1,
    # Tokyo_bay.port1A,
    # Tokyo_bay.port1B,
    # Tokyo_bay.port1C,
    # Tokyo_bay.port1D,
    # Tokyo_bay.port1E,
    # Tokyo_bay.port1F,
    # Tokyo_bay.port2,
    # Tokyo_bay.port2A,
    # Tokyo_bay.port2B,
    # Tokyo_bay.port2C,
    # Tokyo_bay.port2D,
    # Tokyo_bay.port3,
    # else_bay.port1,
    # else_bay.port2
    # else_bay.port3
]

DIR = os.path.dirname(__file__)
dirname = f'{DIR}/real_traj/target'
files = sorted(glob.glob(f"{dirname}/*/*.csv"))

cm = plt.cm.get_cmap('Reds')


### initialize
columns_list = ['date', 'Latitude', 'Longitude', 'time[min]', 'Psi[rad]']
df_rest_all = pd.DataFrame(columns = columns_list, index = None)

interval       = 10     # [min] lower limit to judge that the ship OS rest and run
min_speed      = 0.5    # [knot]
max_speed      = 10     # [knot]
target_OS      = [3, 6] # beathing, lowspeed2
print_interval = 1      # [min]
print_FPS      = 10 / print_interval
upper_limit    = 120    # [min]
margin         = 20     # [min]

### main loop
if ALL_FILE_READ == 0:
    OS_tmp = None
    for i in tqdm.tqdm(range(len(files))):
        ## input the dsy's data from csv
        TIME_SHERIES_DATA_REAL = INPUT_DATA(files[i], ship_status.Lpp, ship_status.B)
        INFO_AROUND_OS(TIME_SHERIES_DATA_REAL, target_OS, interval, min_speed, max_speed, columns_list, OS_tmp)
        OS_tmp = None
        if ((TIME_SHERIES_DATA_REAL['OS'][-1] == 0) or (TIME_SHERIES_DATA_REAL['OS'][-1] == 2)) and not (i == len(files) - 1) and not Path(files[i]).stem == 'S20210617':
            j = 1
            break_sw = 0
            while True:
                TIME_SHERIES_DATA_NEXT = INPUT_DATA(files[i+j], ship_status.Lpp, ship_status.B)
                INFO_AROUND_OS(TIME_SHERIES_DATA_NEXT, target_OS, interval, min_speed, max_speed, columns_list, None)
                # OS_tmp = TIME_SHERIES_DATA_NEXT['OS'][:]
                TIME_SHERIES_DATA_REAL = CONNECT(TIME_SHERIES_DATA_REAL, TIME_SHERIES_DATA_NEXT)
                if i + j == len(files) - 1:
                    break_sw = 1
                for k in range(len(TIME_SHERIES_DATA_NEXT['OS'])):
                    if not TIME_SHERIES_DATA_NEXT['OS'][k] == 2:
                        break_sw = 1
                        break
                if break_sw == 1:
                    break
                j += 1

        ## read the data to analyse about the operation situation
        INFO_AROUND_OS(TIME_SHERIES_DATA_REAL, target_OS, interval, min_speed, max_speed, columns_list, None)

        df_rest_all = pd.concat([df_rest_all, TIME_SHERIES_DATA_REAL['df_rest']])

    df_rest_all.drop_duplicates(subset = 'date', keep = 'last', inplace = True)
    df_rest_all.reset_index(drop = True, inplace = True)


    drop_index = []
    for i in range(len(df_rest_all)):
        list_tmp = []
        date_tmp = df_rest_all.iloc[i,0] + datetime.timedelta(minutes = df_rest_all.iloc[i,3])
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

    files_num = len(files)

    pickle_dump(files_num,f'{DIR}/./optoutput/files_num.pickle')
    pickle_dump(df_rest_all,f'{DIR}/./optoutput/df_rest_all.pickle')
    print(df_rest_all)
else: # load
    df_rest_all  = pickle_load(f'{DIR}/./optoutput/df_rest_all.pickle')
    files_num    = pickle_load(f'{DIR}/./optoutput/files_num.pickle')
    print(df_rest_all)

### output traj
if TRAJ_SW == 0:
    OS_tmp = None
    dirname_traj = 'real_traj/DXT/traj/'# + port.name
    os.makedirs(dirname_traj, exist_ok=True)
    for i in tqdm.tqdm(range(len(files))):
        filename_traj = dirname_traj + '/' + Path(files[i]).stem +  '_traj.png'
        TIME_SHERIES_DATA_REAL = INPUT_DATA(files[i], ship_status.Lpp, ship_status.B)
        INFO_AROUND_OS(TIME_SHERIES_DATA_REAL, target_OS, interval, min_speed, max_speed, columns_list, OS_tmp)
        OS_tmp = None
        if TIME_SHERIES_DATA_REAL['OS'][-1] == 0 and not (i == len(files) - 1) and not Path(files[i]).stem == 'S20210617':
            j = 1
            while True:
                TIME_SHERIES_DATA_NEXT = INPUT_DATA(files[i+j], ship_status.Lpp, ship_status.B)
                INFO_AROUND_OS(TIME_SHERIES_DATA_NEXT, target_OS, interval, min_speed, max_speed, columns_list, None)
                if i + j == len(files) - 1:
                    break
                if np.amax(TIME_SHERIES_DATA_NEXT['OS']) == 0: # the case that next day's OS is always 0: unknown
                    j += 1
                else:
                    break

            JUDGE_OS(TIME_SHERIES_DATA_REAL['OS'], TIME_SHERIES_DATA_NEXT['OS'], interval)
            OS_tmp = TIME_SHERIES_DATA_NEXT['OS'][:]

        OUTPUT_TRAJ(TIME_SHERIES_DATA_REAL, map_chip, TIME_SHERIES_DATA_REAL['df_rest'], filename_traj)

## plot the rest points and trajectory of all date in target files to ONE figure
if OVERVIEW_SW == 0:
    ### classify the trajectory to each ports by the restpoint latlong
    for port in (focused_port):
        port.target_files = []
    for port in (focused_port):
        if port == overall:
            port.target_files = files
        else:
            for i in range(len(df_rest_all['date'])):
                if (port.minY_lat <= df_rest_all.iloc[i,1] <= port.maxY_lat) and (port.minY_long <= df_rest_all.iloc[i,2] <= port.maxY_long):
                    port.target_files.append(dirname + 'S' + df_rest_all.iloc[i,0].date().strftime('%Y%m') + '/S' + df_rest_all.iloc[i,0].date().strftime('%Y%m%d' + '.csv'))
                    if len(port.target_files) >= 2:
                        if port.target_files[-1] == port.target_files[-2]:
                            port.target_files = port.target_files[:-1]
    for port in focused_port:
        OUTPUT_OVERVIEW(port, map_chip, ship_status, df_rest_all, upper_limit, cm, files_num, target_OS, interval, min_speed, max_speed, columns_list)

### output of csv and mp4,  2022/12/06
if CSV_SW == 0 or MOVIE_SW == 0:
    ## initialize
    for port in focused_port:
        port.plot_count = 0
        if MOVIE_SW == 0:
            dirname_mp4 = 'real_traj/DXT/movie/' + port.name
            os.makedirs(dirname_mp4, exist_ok=True)
        if CSV_SW == 0:
            dirname_csv = 'real_traj/DXT/csv/'   + port.name
            os.makedirs(dirname_csv, exist_ok=True)
    ## loop by df_rest_all
    files_abs = [os.path.abspath(p) for p in files]
    for i in tqdm.tqdm(range(len(df_rest_all))):
        ## check the rest point by the focused_port
        date_key = df_rest_all.iloc[i, 0].date().strftime('%Y%m%d')
        file = glob.glob(os.path.join(dirname, "**", f"S{date_key}.csv"), recursive=True)[0]
        file_i = files_abs.index(os.path.abspath(file))
        ## input the dsy's data from csv
        TIME_SHERIES_DATA_REAL = INPUT_DATA(file, ship_status.Lpp, ship_status.B)
        ## read the data to analyse about the operation situation
        INFO_AROUND_OS(TIME_SHERIES_DATA_REAL, target_OS, interval, min_speed, max_speed, columns_list, None)
        break_sw = 0 #0: no break, 1: break by right classification, 2: break by error
        k = 1
        while True:
            for j in range(len(TIME_SHERIES_DATA_REAL['TIME'])):
                if TIME_SHERIES_DATA_REAL['TIME'][j] == df_rest_all.iloc[i,0]:
                    time_i = j
                    if j == 0:
                        break_sw = 2
                        break
                    elif TIME_SHERIES_DATA_REAL['OS'][j-1] == 3 or TIME_SHERIES_DATA_REAL['OS'][j-1] == 6:
                        break_sw = 1
                        break
                    elif TIME_SHERIES_DATA_REAL['OS'][j-1] == 0:
                        if file_i <= k  or Path(files[file_i-k]).stem == 'S20210617':
                            break_sw = 2
                            break
                        else:
                            TIME_SHERIES_DATA_LAST = INPUT_DATA(files[file_i-k], ship_status.Lpp, ship_status.B)
                            INFO_AROUND_OS(TIME_SHERIES_DATA_LAST, target_OS, interval, min_speed, max_speed, columns_list, None)
                            TIME_SHERIES_DATA_REAL = CONNECT(TIME_SHERIES_DATA_LAST, TIME_SHERIES_DATA_REAL)
                            INFO_AROUND_OS(TIME_SHERIES_DATA_REAL, target_OS, interval, min_speed, max_speed, columns_list, None)
                    else:
                        # print('error: ' + Path(file).stem)
                        break_sw = 3
                        break
            if break_sw == 1 or break_sw == 2 or break_sw == 3:
                break
        if break_sw == 1:
            datetime_tmp = datetime.datetime(df_rest_all.iloc[i,0].year,  df_rest_all.iloc[i,0].month, df_rest_all.iloc[i,0].day, 23,59)
            if df_rest_all.iloc[i,0] + datetime.timedelta(minutes = df_rest_all.iloc[i,3]) <= datetime_tmp:
                if df_rest_all.iloc[i,3] >= margin:
                    # print('OUTPUT_CSV1')
                    tt_target_start = TIME_SHERIES_DATA_REAL['tt'][TIME_SHERIES_DATA_REAL['tt'].index(time_i)-1]
                    tt_target_end   = time_i + margin
                else:
                    # print('OUTPUT_CSV2')
                    tt_target_start = TIME_SHERIES_DATA_REAL['tt'][TIME_SHERIES_DATA_REAL['tt'].index(time_i)-1]
                    tt_target_end   = TIME_SHERIES_DATA_REAL['tt'][TIME_SHERIES_DATA_REAL['tt'].index(time_i)+1]
            elif file_i == files[-1]:
                # print('OUTPUT_CSV3')
                tt_target_start = TIME_SHERIES_DATA_REAL['tt'][TIME_SHERIES_DATA_REAL['tt'].index(time_i)-1]
                tt_target_end   = len(TIME_SHERIES_DATA_REAL['TIME'])

            else:
                TIME_SHERIES_DATA_NEXT = INPUT_DATA(files[file_i+1], ship_status.Lpp, ship_status.B)
                INFO_AROUND_OS(TIME_SHERIES_DATA_NEXT, target_OS, interval, min_speed, max_speed, columns_list, None)
                TIME_SHERIES_DATA_REAL = CONNECT(TIME_SHERIES_DATA_REAL, TIME_SHERIES_DATA_NEXT)
                if df_rest_all.iloc[i,3] >= margin:
                    # print('OUTPUT_CSV4')
                    tt_target_start = TIME_SHERIES_DATA_REAL['tt'][TIME_SHERIES_DATA_REAL['tt'].index(time_i)-1]
                    tt_target_end   = time_i + margin
                else:
                    # print('OUTPUT_CSV5')
                    tt_target_start = TIME_SHERIES_DATA_REAL['tt'][TIME_SHERIES_DATA_REAL['tt'].index(time_i)-1]
                    tt_target_end   = TIME_SHERIES_DATA_REAL['tt'][TIME_SHERIES_DATA_REAL['tt'].index(time_i)+1]

            for port in focused_port:
                dirname_mp4 = 'real_traj/DXT/movie/' + port.name
                dirname_csv = 'real_traj/DXT/csv/'   + port.name
                if (port.minY_lat <= df_rest_all.iloc[i,1] <= port.maxY_lat) and (port.minY_long <= df_rest_all.iloc[i,2] <= port.maxY_long):
                    port.plot_count += 1
                    if CSV_SW == 0:
                        # print('test')
                        filename_csv = dirname_csv+ '/' + df_rest_all.iloc[i,0].strftime('%Y%m%d_%H%M') + port.name + '_' + OS_list[TIME_SHERIES_DATA_REAL['OS'][time_i-1]] + '.csv'
                        OUTPUT_CSV(  TIME_SHERIES_DATA_REAL, filename_csv, tt_target_start, tt_target_end)
                    if MOVIE_SW == 0:
                        # make images directory
                        img_outdir = './img/' + Path(files[file_i]).stem
                        os.makedirs(img_outdir, exist_ok=True)

                        filename_mp4 = dirname_mp4 + '/' + df_rest_all.iloc[i,0].strftime('%Y%m%d_%H%M') + port.name + '_' + OS_list[TIME_SHERIES_DATA_REAL['OS'][time_i-1]] + '.mp4'
                        OUTPUT_MOVIE(TIME_SHERIES_DATA_REAL, ship_status.shape, img_outdir, print_interval, print_FPS, filename_mp4, 0, tt_target_start, tt_target_end, map_chip)
                        shutil.rmtree(img_outdir)
        elif break_sw == 2:
            # print('break by the continuity matter of files')
            pass
        elif break_sw == 3:
            # print('break by exception')
            pass

    for port in focused_port:
        print('Output: '+ str(port.plot_count) + ' in ' + str(len(df_rest_all)) + ' files in the case of ' + port.name)



