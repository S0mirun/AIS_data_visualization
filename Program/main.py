import numpy as np
import pandas as pd
import matplotlib as mpl
import shutil
import os
import glob
import tqdm
from pathlib import Path
mpl.matplotlib_fname()


from Input import INPUT_DATA, INPUT_DATA_F, READ_LATLONG, READ_SETTINGS, convert_to_xy, GET_BERTHING_DATA

from Output import OUTPUT_FIG, OUTPUT_MOVIE

from spline_test import spline_test

from subroutine import map_chip

class ship_status:
    Lpp = 103.8 #[m]
    B   = 16    #[m]

### initiaization

## parameter setting
class latlong_24h:
    interval_ship_shape_plot = 10 # min
    plot_mode = 0
class latlong_berthing:
    interval_ship_shape_plot = 10 # min
    plot_mode = 1
class XY_berthing:
    interval_ship_shape_plot = 10 # min
    plot_mode = 2
class XY_compare_with_CMA:
    interval_ship_shape_plot = 12 # time_step
    plot_mode = 3
class XY_berthing_CMA:
    interval_ship_shape_plot = 10 # min
    plot_mode = 4

setting = XY_compare_with_CMA

## define time step size of drawing ship shape
interval = setting.interval_ship_shape_plot # min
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
    'INTERVAL':interval
}

### main loop

### case ID
case_ID = 71
t_start =   0#15 * 60 + 42 # 15:42
t_end   = 23 * 60 + 59 + 1 #16 * 60 + 13 + 1 # 16:13
file_i = 1
files = glob.glob('real_traj/S202011/S20201112.csv')
for file in tqdm.tqdm(files):
    # print('\r', 'file = ' + str(file_i) + '/' + str(len(files)), end = '')
## input data

    TIME_SHERIES_DATA_REAL = INPUT_DATA(file, ship_status.Lpp, ship_status.B)
    df_traj = pd.DataFrame(
        data={
            'latitude'  : TIME_SHERIES_DATA_REAL['MS_NORTH_LATITUDE_DECIMAL'][t_start:t_end],
            'longitude' : TIME_SHERIES_DATA_REAL['MS_EAST_LONGITUDE_DECIMAL'][t_start:t_end]
        }
    )
    df_traj.to_csv('mapdata/yokkaichi_csv_files/traj_test.csv')
    df_traj2 = pd.DataFrame(
        data={
            'TIME'      : TIME_SHERIES_DATA_REAL['TIME'][t_start:t_end],
            'latitude'  : TIME_SHERIES_DATA_REAL['MS_NORTH_LATITUDE_DECIMAL'][t_start:t_end],
            'longitude' : TIME_SHERIES_DATA_REAL['MS_EAST_LONGITUDE_DECIMAL'][t_start:t_end],
            'U_GPS'     : TIME_SHERIES_DATA_REAL['SHIP_SPEED_GPS'][t_start:t_end],
            'U_log'     : TIME_SHERIES_DATA_REAL['SHIP_SPEED_LOG'][t_start:t_end],
            'psi_gyro'  : TIME_SHERIES_DATA_REAL['HEAD_ANGLE_GYRO'][t_start:t_end],

        }
    )
    df_traj2.to_csv('mapdata/yokkaichi_csv_files/traj_debug.csv')

    # settings = READ_SETTINGS('CMA-ES/settings/setting_y' + str(case_ID) + '.txt')
    for name in ['traj_test']:
            convert_to_xy(name = name)
    df = pd.read_csv('mapdata/yokkaichi_csv_files/'+ 'traj_test'+'_xy.csv')
    traj_real_X = df['x [m]'][:]
    traj_real_Y = df['y [m]'][:]
    # X_fitted, Y_fitted = spline_test(TIME_SHERIES_DATA_REAL['TIME'][t_start:t_end], TIME_SHERIES_DATA_REAL['MS_EAST_LONGITUDE_DECIMAL'][t_start:t_end])


    GET_BERTHING_DATA(TIME_SHERIES_DATA_REAL, traj_real_X, traj_real_Y, t_start, t_end)

    if setting.plot_mode == 2 or setting.plot_mode == 3:
        pass # latlong to XY conversion
    if setting.plot_mode == 3:
        pass
        # get the settings of CMA, and time sheries data
        # TIME_SHERIES_DATA_F = INPUT_DATA_F('CMA-ES/traj/traj'+ str(case_ID) + '.csv')
    df = pd.read_csv('mapdata/yokkaichi_csv_files/berth_simplified_xy.csv')
    berth_X = df['x [m]'][:]
    berth_Y = df['y [m]'][:]
    # output to figure
    # OUTPUT_FIG(TIME_SHERIES_DATA_F, ship_shape, berth_X, berth_Y, traj_real_X, traj_real_Y, TIME_SHERIES_DATA_REAL, setting.plot_mode, settings, case_ID)

    ## output to movie
    print_interval = 30 #[min]
    print_FPS      = 10 / print_interval

    # make images directory
    img_outdir = './img/' + Path(file).stem
    os.makedirs(img_outdir, exist_ok=True)

    # file name setting
    filename = 'Output/' + Path(file).stem + '_manualXT.mp4'

    # make movie
    OUTPUT_MOVIE(TIME_SHERIES_DATA_REAL, ship_shape, img_outdir, print_interval, print_FPS, filename, case_ID, t_start, t_end, map_chip)

    # delete images files
    shutil.rmtree(img_outdir)

