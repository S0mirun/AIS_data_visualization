### 生データの欠損率を調べる
# ログ取得を停止している時間帯，日時を調べる
# 上記以外での欠損を調べる
# 全データの時間を表示する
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

from subroutine import ship_status
from Input import INPUT_DATA

dirname = 'real_traj/target/'
files = glob.glob(dirname + '*/*.csv')

# 日付チェック
day_list = pd.date_range(start='20200901', end='20211231', freq='D')
filename_list = []
defected_list = []
for i in range(len(day_list)):
    filename_list.append(dirname + 'S' + day_list[i].strftime('%Y%m') + '/S' + day_list[i].strftime('%Y%m%d') + '.csv')
for i in range(len(filename_list)):
    if not filename_list[i] in files:
        defected_list.append(filename_list[i])

AIS_OFF_COUNT = 0
AIS_OFF_COUNT_REST = 0
for i in tqdm.tqdm(range(len(files))):
    TIME_SHERIES_DATA_REAL = INPUT_DATA(files[i], ship_status.Lpp, ship_status.B)
    if not len(TIME_SHERIES_DATA_REAL['AIS_OFF']) == 0:
        for j in range(len(TIME_SHERIES_DATA_REAL['AIS_OFF_i'])):
            if TIME_SHERIES_DATA_REAL['SHIP_SPEED_GPS'][TIME_SHERIES_DATA_REAL['AIS_OFF_i'][j]] <= 0.5:
                AIS_OFF_COUNT_REST += 1
        AIS_OFF_COUNT += len(TIME_SHERIES_DATA_REAL['AIS_OFF'])
# print(AIS_OFF_COUNT)
# print(AIS_OFF_COUNT_REST)
# 日数
print(len(files))
print(len(day_list))
print(len(files) * 24 * 60 - AIS_OFF_COUNT)
print(len(files) * 24 * 60 - AIS_OFF_COUNT + AIS_OFF_COUNT_REST)
