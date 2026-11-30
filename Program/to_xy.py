
import pandas as pd
import coord_conv
import numpy as np

def convert_to_xy(name):

    lonlat_df = pd.read_csv('mapdata/sakai_csv_files/{}.csv'.format(name))

    theta_berth = 126.58647967746278 # 17.6 - 90 
    lon_origin = 135.42769061534287 # 2021/11/12 16:13 fix
    # 135 + 31.484779127149817 / 60 135.52474631878584
    lat_origin = 34.57644130480116 # 2021/11/12 16:13 fix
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
        x_point, y_point = x_point - 0.06352340616454502, y_point - 0.10797887276750123
        xy_array[i] = np.array([x_point, y_point])
    
    xy_df = pd.DataFrame(xy_array, columns = ['x [m]', 'y [m]'])
    xy_df.to_csv('mapdata/sakai_csv_files/{}_xy.csv'.format(name))

    L = 103.8
    xy_over_Lpp_df = xy_df / L
    xy_over_Lpp_df.to_csv('mapdata/sakai_csv_files/{}_xy_over_Lpp.csv'.format(name))

for name in ['berth_simplified']:
    convert_to_xy(name = name)