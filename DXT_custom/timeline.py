import os

import numpy as np
import pandas as pd

VERSION  = 1
DAY_MIN  = 1440
ARRAYS   = ('NORTH_LATITUDE_DECIMAL', 'EAST_LONGITUDE_DECIMAL', 'MS_NORTH_LATITUDE_DECIMAL', 'MS_EAST_LONGITUDE_DECIMAL',
            'HEAD_ANGLE_GPS', 'HEAD_ANGLE_GYRO', 'SHIP_SPEED_GPS', 'SHIP_SPEED_LOG', 'SHIP_SPEED_JUDGE',
            'WIND_DIRECTION_DEG', 'WIND_VELOCITY_MPS')
FLAGS    = ('OBSERVED', 'GYRO_VALID')


def FINGERPRINT(files, ship):
    stats = [(os.path.basename(f), os.path.getsize(f), os.path.getmtime(f)) for f in files]
    return (VERSION, ship.name, ship.Lpp, ship.B, ship.X_gps, ship.Y_gps, ship.speed_source, tuple(stats))


def BUILD_TIMELINE(files, file_dates, load_day):
    n = ((file_dates[-1] - file_dates[0]).days + 1) * DAY_MIN
    timeline = {k: np.zeros(n) for k in ARRAYS}
    timeline.update({k: np.zeros(n, dtype=bool) for k in FLAGS})
    timeline['TIME'] = pd.date_range(file_dates[0], periods=n, freq='1min')
    filled = 0
    for path, date in zip(files, file_dates):
        first = (date - file_dates[0]).days * DAY_MIN
        day = load_day(path)
        for k in ARRAYS:
            if first > filled:
                timeline[k][filled:first] = timeline[k][filled - 1]
            timeline[k][first:first + DAY_MIN] = day[k]
        for k in FLAGS:
            timeline[k][first:first + DAY_MIN] = day[k]
        filled = first + DAY_MIN
    return timeline


def true_runs(mask):
    edge = np.flatnonzero(np.diff(np.r_[False, mask, False].astype(np.int8)))
    return np.column_stack([edge[::2], edge[1::2] - 1])


def SLICE(timeline, first, last):
    data = {k: v[first:last] for k, v in timeline.items() if k != 'tt'}
    off = ~data['OBSERVED']
    runs = true_runs(off)
    data['AIS_OFF_i']     = np.flatnonzero(off).tolist()
    data['AIS_OFF']       = list(data['TIME'][off])
    data['AIS_OFF_START'] = [data['TIME'][a] for a, _ in runs]
    data['AIS_OFF_END']   = [data['TIME'][b] for _, b in runs]
    if 'OS' in data:
        data['tt'] = [0] + (np.flatnonzero(np.diff(data['OS'])) + 1).tolist()
    return data
