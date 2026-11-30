import numpy as np
import pandas as pd
import matplotlib as mpl
import shutil
import os
import glob
import tqdm
from pathlib import Path

from Input import READ_SETTINGS, READ_OUTPUTCMAES, PLOT_CONV, output_Xopt_to_txt, INPUT_DATA_F, INPUT_DATA, convert_to_xy, GET_BERTHING_DATA
from Input import pickle_dump, pickle_load
from Output import OUTPUT_FIG
from subroutine import load_target_ship_shape_parameter

import cal_traj


### Output conv
## inital settings
# read settings
case_ID = 260
LOAD_PRESERVED_PARAMETER = 0 # 0: read new, 1: load
settings = READ_SETTINGS('CMA-ES/settings/setting_s' + str(case_ID) + '.txt')
target_plot = 'real_traj/DXT/csv/_Osaka_port1A/20210702_1048_Osaka_port1A_beathing.csv'
target_berth_simplified = 'mapdata/sakai_csv_files/berth_simplified_xy.csv'
bt = 0; st = 0
if (settings['bt_sw'] ==1):bt = 1
if (settings['st_sw'] ==1):st = 1
PointNum = int(settings['tmax'] / settings['dtc']) - 1
dim = ( PointNum + 1 ) * (2 + bt + st) + 1
step_max = ( PointNum + 1 ) * int(settings['dtc']/settings['dts'])

# make directory of result files(csv and png file of traj., transition of object function)
savedir = 'Output/CMA-ES/case' + str(case_ID) + '/'
os.makedirs(savedir, exist_ok = True)

# calculate standard value of object function with settings
tf_max = settings['tmin'] + (settings['tmax'] - settings['tmin']) * 0.5
obj_standard = 0.0
if settings['obj_type'] == 3:
    xf_tol_weighted = np.zeros(6)
    for i in range(6):
        if i == 0 or i == 2: # X, Y
            xf_tol_weighted[i] = settings['tolerance'][i] / settings['w3'][0]
        if i == 1 or i == 3: # u, vm
            xf_tol_weighted[i] = settings['tolerance'][i] / settings['w3'][1]
        if i == 4: # psi
            xf_tol_weighted[i] = settings['tolerance'][i] * settings['w3'][2]
        if i == 5: # r
            xf_tol_weighted[i] = settings['tolerance'][i] * settings['w3'][0] / settings['w3'][1]
    obj_standard += np.dot(xf_tol_weighted, xf_tol_weighted) * tf_max

# read outputCMAES
if LOAD_PRESERVED_PARAMETER == 0: # read new
    XXopt, CMAresult = READ_OUTPUTCMAES(dim, 'CMA-ES/result/case' + str(case_ID) + '/OutputCmaes.txt')
    pickle_dump(XXopt,'./optoutput/XXopt.pickle')
    pickle_dump(CMAresult,'./optoutput/CMAresult.pickle')
else: # load
    XXopt      = pickle_load('./optoutput/XXopt.pickle')
    CMAresult  = pickle_load('./optoutput/CMAresult.pickle')
cal_traj.mod2.xx = XXopt['Xopt'][0][:]
# output png file
PLOT_CONV(dim, CMAresult, savedir, obj_standard, case_ID)

### get XXopt vector
output_Xopt_to_txt(dim,XXopt)

### Calculate trajectory from XXopt (with f2py module)
df = pd.read_csv('inputfile/principal_particulars_EssoOsaka3m.csv', usecols = ['value'])
pp = np.empty(len(df))
pp[:] = df.values[:,0]

scale = 103.8/3
pp_scaled = pp[:]
pp_scaled[0]  = pp[0]  * scale # lpp
pp_scaled[1]  = pp[1]  * scale # breadth
pp_scaled[2]  = pp[2]  * scale # draft
pp_scaled[5]  = pp[5]  * scale # dia_prop
pp_scaled[7]  = pp[7]  * scale**2 # area_rudder
pp_scaled[9]  = pp[9]  * scale # x_pos_rudder
pp_scaled[10] = pp[10] * scale # D_bthrust
pp_scaled[11] = pp[11] * scale # D_sthrust
pp_scaled[12] = pp[12] * scale # x_bowthrust_loc
pp_scaled[13] = pp[13] * scale # x_stnthrust_loc
pp_scaled[15] = pp[15] * scale**2 # area_projected_trans
pp_scaled[16] = pp[16] * scale**2 # area_projected_lateral
pp_scaled[17] = pp[17] * scale**2 # AOD
pp_scaled[18] = pp[18] * scale # LCW
pp_scaled[19] = pp[19] * scale # LCBR
pp_scaled[20] = pp[20] * scale # HBR
pp_scaled[21] = pp[21] * scale # HC

cal_traj.mod2.pp = pp_scaled[:]

class ship_status:
    Lpp = pp_scaled[0]
    B   = pp_scaled[1]

df = pd.read_csv('inputfile/MMG_params_EssoOsaka3m.csv', usecols = ['value'])
mmg_params = np.empty(len(df))
mmg_params[:] = df.values[:,0]

cal_traj.mod2.mmg_params = mmg_params[:]
# wind information
cal_traj.mod2.windd = np.zeros(step_max)
cal_traj.mod2.windv = np.zeros(step_max)
if settings['wind_sw'] == 0: # no wind
    pass
elif settings['wind_sw'] == 1: # regular wind
    cal_traj.mod2.windd[:] = settings['windd']
    cal_traj.mod2.windv[:] = settings['windv']
cal_traj.mod2.traj  = np.zeros((step_max, 15)) # time, X, u, Y, vm, psi, r, delta_rudder(direction), delta_rudder(real), n_prop(direction), n_prop(real), n_bt, n_st, windd, windv
cal_traj.mod2.xsave = np.zeros((step_max, 6))  #       X, u, Y, vm, psi, r

cal_traj.mod2.Xfin   = settings['end_point'][:] # direction value
cal_traj.mod2.xf_tol = settings['tolerance'][:]
cal_traj.mod2.w1     = settings['w1']
cal_traj.mod2.w2     = settings['w2']
cal_traj.mod2.wl     = settings['w3'][0]
cal_traj.mod2.wU     = settings['w3'][1]
cal_traj.mod2.wpsi   = settings['w3'][2]

cal_traj.mod2.w_WP_pen = settings['W_WP_pen']
cal_traj.mod2.n_WP     = settings['n_WP']
cal_traj.mod2.x_WP     = settings['x_WP']
cal_traj.mod2.U_WP     = settings['U_WP']
cal_traj.mod2.y_WP     = settings['y_WP']
cal_traj.mod2.psi_WP   = settings['psi_WP']
cal_traj.mod2.r_WP     = settings['r_WP']

cal_traj.mod2.d_WP_tol   = settings['d_WP_tol']
cal_traj.mod2.U_WP_tol   = settings['U_WP_tol']
cal_traj.mod2.psi_WP_tol = settings['psi_WP_tol']
cal_traj.mod2.r_WP_tol   = settings['r_WP_tol']

cal_traj.mod2.longi_margin_max_long  = settings['margin'][0]
cal_traj.mod2.longi_margin_max_short = settings['margin'][1]
cal_traj.mod2.longi_margin_min       = settings['margin'][2]
cal_traj.mod2.width_margin_max       = settings['margin'][3]
cal_traj.mod2.width_margin_min       = settings['margin'][4]
cal_traj.mod2.upper_lim_speed_margin = settings['margin'][5]
cal_traj.mod2.lower_lim_speed_margin = settings['margin'][6]

cal_traj.mod2.Num_land          = settings['berth_num']
cal_traj.mod2.Num_point_in_land = settings['berth_point_num'][0]
cal_traj.mod2.format_input      = settings['input_format']
cal_traj.mod2.origin_switch     = settings['local_coord_origin']
cal_traj.mod2.format_berth      = settings['berth_type']
cal_traj.mod2.obj_switch        = settings['obj_type']

cal_traj.mod2.x_land = settings['berth_point1'][:,0]
cal_traj.mod2.y_land = settings['berth_point1'][0,:]

cal_traj.mod2.berth_sim(dim, PointNum, settings['tmin'], settings['tmax'], settings['max_rudder_angle'],
settings['max_prop_rev'], settings['max_bt'], settings['max_st'], settings['bt_sw'], settings['st_sw'],
settings['start_point'], settings['dtc'], settings['dts'], step_max)
### output trajectory
df = pd.DataFrame(cal_traj.mod2.traj)

tf = settings['tmin'] + (settings['tmax'] - settings['tmin']) * (XXopt['Xopt'][0][0] + 1) * 0.5
step = int(tf / settings['dts']) 
df = df.iloc[:step, :]

df = df.rename(columns={
    0  : 'time',
    1  : ' X',
    2  : ' u',
    3  : ' Y',
    4  : ' vm',
    5  : ' psi',
    6  : ' r',
    7  : ' delta_rudder(direction)',
    8  : ' delta_rudder(real)',
    9  : ' n_prop(direction)',
    10 : ' n_prop(real)',
    11 : ' n_bt',
    12 : ' n_st',
    13 : ' windd',
    14 : ' windv'
    })

df.to_csv(savedir + 'simulation_traj.csv', index = None)
t_start = 15 * 60 + 42 # 15:42
t_end   = 16 * 60 + 13 + 1 # 16:13
files = glob.glob(target_plot)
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

    for name in ['traj_test']:
        convert_to_xy(name = name)
    df = pd.read_csv('mapdata/yokkaichi_csv_files/'+ 'traj_test'+'_xy.csv')
    traj_real_X = df['x [m]'][:]
    traj_real_Y = df['y [m]'][:]

    TIME_SHERIES_DATA_F = INPUT_DATA_F(savedir + 'simulation_traj.csv')
    df = pd.read_csv(target_berth_simplified)
    berth_X = df['x [m]'][:]
    berth_Y = df['y [m]'][:]

    ## define time step size of drawing ship shape
    interval = 12 # min
    ## input pp and status
    L = ship_status.Lpp # * 0.0000090138
    B = ship_status.B #   * 0.0000109544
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

    ship_shape_targetship = load_target_ship_shape_parameter('inputfile/Targetship_fixed.csv', interval)
    GET_BERTHING_DATA(TIME_SHERIES_DATA_REAL, traj_real_X, traj_real_Y, t_start, t_end)
    # output to figure
    OUTPUT_FIG(TIME_SHERIES_DATA_F, ship_shape_targetship, berth_X, berth_Y, traj_real_X, traj_real_Y, TIME_SHERIES_DATA_REAL, 3, settings, case_ID, tf, savedir = savedir)


