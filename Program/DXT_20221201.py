# data extraction from the trajectory for berthing, unberthing, etc
# details are written in ***.md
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

import pickle

plt.rcParams['font.family']       = 'Times New Roman'
plt.rcParams['xtick.direction']   = 'in'
plt.rcParams['ytick.direction']   = 'in'
plt.rcParams['xtick.major.width'] = 1.0
plt.rcParams['ytick.major.width'] = 1.0
plt.rcParams['mathtext.fontset']  = 'stix'
plt.rcParams['font.size']         = 15
plt.rcParams['axes.linewidth']    = 1.0
plt.rcParams["legend.framealpha"] = 1.0

from Input import INPUT_DATA, READ_LATLONG, INFO_ARONUD_OS, pickle_dump, pickle_load


from Output import OUTPUT_MOVIE, OUTPUT_CSV, OUTPUT_TRAJ, OUTPUT_OVERVIEW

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
    class port2:
        gridspace = 2
        minY_lat = 34.670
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

    port_list = [port1, port2, port3]
class yokkaichi_bay:
    gridspace = 1
    minY_lat = 34.7
    maxY_lat = 35.0
    minY_long = 136.6
    maxY_long = 136.9
    name = '_Yokkaichi'
    type = 'bay'
    port_list = []


class Tokyo_bay:
    gridspace = 1
    minY_lat = 35.2
    maxY_lat = 35.7
    minY_long = 139.6
    maxY_long = 140.2
    name = '_Tokyo'
    type = 'bay'
    port_list = []

class ship_status:
    Lpp = 103.8 #[m]
    B   = 16    #[m]
## input pp and status
L   = ship_status.Lpp * 0.0000090138
B   = ship_status.B   * 0.0000109544
## get X-Y position of ship shape
X = np.array([-L/2, L/4, L/2,L/4,-L/2,-L/2])
Y = np.array([-B/2,-B/2, 0,  B/2, B/2,-B/2])
## convert X-Y to r-theta
R     = np.empty(6)
THETA = np.empty(6)
R[:]     = (X[:] ** 2 + Y[:] ** 2) ** (1/2)
THETA[:] = np.arctan2(Y[:],X[:])
ship_shape = {
    'R':R[:],
    'THETA':THETA[:],
    'INTERVAL':12
}


### switch the output mode
ALL_FILE_READ = 0 # read initial csv to get the target files 0:ON, 1:OFF
MOVIE_SW      = 1 # show movies of each day's selected OS    0:ON, 1:OFF
CSV_SW        = 0 # show csv files of eaac day's selected OS 0:0N, 1:OFF
TRAJ_SW       = 1 # plot trajectories of each day            0:0N, 1:OFF
OVERVIEW_SW   = 1 # plot all days' trajectory in a figure    0:ON, 1:OFF

focused_port = [
    overall,
    # sakai_bay,
    # sakai_bay.port1,
    # sakai_bay.port2,
    # sakai_bay.port3,
    # yokkaichi_bay,
    # Tokyo_bay
]

dirname = 'real_traj/target/'
files = glob.glob(dirname + 'S202009/*.csv')

columns_list = ['date', 'Latitude', 'Longitude', 'time[min]']
df_rest_all = pd.DataFrame(columns = columns_list)

map_chip = [
    'honshu',
    'shikoku',
    'hokkaidou',
    'sadoshima',
    'awazishima',
    'island_sakai1',
    'island_sakai2',
    'kyusyu',
    'shimoshima_kyusyu',
    'kasumigaura',
    'island_tokyo1',
    'island_tokyo2',
    'island_tokyo3'
]
interval  = 10  # [min] lower limit to judge that the ship OS rest and run
min_speed = 0.5 # [knot]
max_speed = 10  # [knot]
target_OS = [3, 6] # beathing, lowspeed2
print_interval = 1 #[min]
print_FPS      = 10 / print_interval
upper_limit = 120 #[min]


cm = plt.cm.get_cmap('Reds')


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

overnight_log = []


### main loop
if ALL_FILE_READ == 0:
    for file in tqdm.tqdm(files):
        ## input the dsy's data from csv
        TIME_SHERIES_DATA_REAL = INPUT_DATA(file, ship_status.Lpp, ship_status.B)

        ## read the data to analyse about the operation situation
        INFO_ARONUD_OS(TIME_SHERIES_DATA_REAL, target_OS, interval, min_speed, max_speed, columns_list)
        if TIME_SHERIES_DATA_REAL['OS'][-1] == 0:
            overnight_log.append(file)
        df_rest_all = pd.concat([df_rest_all, TIME_SHERIES_DATA_REAL['df_rest']])
    files_num = len(files)
    pickle_dump(files_num,'./optoutput/files_num.pickle')
    pickle_dump(df_rest_all,'./optoutput/df_rest_all.pickle')
    for i in range(len(overnight_log)):
        print(overnight_log[i])
else: # load
    df_rest_all  = pickle_load('./optoutput/df_rest_all.pickle')
    files_num    = pickle_load('./optoutput/files_num.pickle')


### make the process OS unknown, around 0:00 and 23:59

### classify the trajectory to each ports by the restpoint latlong
for port in (focused_port):
    port.target_files = []
    if port == overall:
        port.target_files = files
    for i in range(len(df_rest_all['date'])):
        if (port.minY_lat <= df_rest_all.iloc[i,1] <= port.maxY_lat) and (port.minY_long <= df_rest_all.iloc[i,2] <= port.maxY_long):
            port.target_files.append(dirname + 'S' + df_rest_all.iloc[i,0].date().strftime('%Y%m') + '/S' + df_rest_all.iloc[i,0].date().strftime('%Y%m%d' + '.csv'))
            if len(port.target_files) >= 2:
                if port.target_files[-1] == port.target_files[-2]:
                    port.target_files = port.target_files[:-1]

 ### output
for port in focused_port:
    for file in tqdm.tqdm(port.target_files):
        ## input the dsy's data from csv
        TIME_SHERIES_DATA_REAL = INPUT_DATA(file, ship_status.Lpp, ship_status.B)
        ## read the data to analyse about the operation situation
        INFO_ARONUD_OS(TIME_SHERIES_DATA_REAL, target_OS, interval, min_speed, max_speed, columns_list)
        # df_rest_all = pd.concat([df_rest_all, TIME_SHERIES_DATA_REAL['df_rest']])

        ## output traj.
        if TRAJ_SW == 0:
            dirname_traj = 'real_traj/DXT/traj/' + port.name
            os.makedirs(dirname_traj, exist_ok=True)
            filename_traj = dirname_traj + '/' + Path(file).stem +  '_traj.png'
            OUTPUT_TRAJ(TIME_SHERIES_DATA_REAL, map_chip, TIME_SHERIES_DATA_REAL['df_rest'], filename_traj)

        ## show movie and csv of target trajectory 
        if MOVIE_SW == 0 or CSV_SW == 0:
            dirname_mp4 = 'real_traj/DXT/movie/' + port.name
            dirname_csv = 'real_traj/DXT/csv/'   + port.name
            if MOVIE_SW == 0:
                os.makedirs(dirname_mp4, exist_ok=True)
            if CSV_SW == 0:
                os.makedirs(dirname_csv, exist_ok=True)

            count_list = {'count_0' : 0, 'count_1' : 0, 'count_2' : 0, 'count_3' : 0, 'count_4' : 0, 'count_5' : 0, 'count_6' : 0}
            for i in range(len(TIME_SHERIES_DATA_REAL['tt_target'])):
                # make images directory
                img_outdir = './img/' + Path(file).stem
                os.makedirs(img_outdir, exist_ok=True)

                # filename setting by OS
                OS_type = OS_list[TIME_SHERIES_DATA_REAL['OS'][TIME_SHERIES_DATA_REAL['tt_target'][i]]]
                count_list['count_' + str(TIME_SHERIES_DATA_REAL['OS'][TIME_SHERIES_DATA_REAL['tt_target'][i]])] += 1
                filename_mp4 = dirname_mp4 + '/' + Path(file).stem + '_' + OS_type + '_' + str(count_list['count_' + str(TIME_SHERIES_DATA_REAL['OS'][TIME_SHERIES_DATA_REAL['tt_target'][i]])]) + '.mp4'
                filename_csv = dirname_csv + '/' + Path(file).stem + '_' + OS_type + '_' + str(count_list['count_' + str(TIME_SHERIES_DATA_REAL['OS'][TIME_SHERIES_DATA_REAL['tt_target'][i]])]) + '.csv'
                if CSV_SW == 0:
                    OUTPUT_CSV(  TIME_SHERIES_DATA_REAL, filename_csv, TIME_SHERIES_DATA_REAL['tt_target'][i], TIME_SHERIES_DATA_REAL['tt_target_end'][i])
                if MOVIE_SW == 0:
                    OUTPUT_MOVIE(TIME_SHERIES_DATA_REAL, ship_shape, img_outdir, print_interval, print_FPS, filename_mp4, 0, TIME_SHERIES_DATA_REAL['tt_target'][i], TIME_SHERIES_DATA_REAL['tt_target_end'][i])
                    shutil.rmtree(img_outdir)

## plot the rest points for one manth to map
if OVERVIEW_SW == 0:
    for port in focused_port:
        OUTPUT_OVERVIEW(port, map_chip, ship_status, df_rest_all, upper_limit, cm, files_num)




