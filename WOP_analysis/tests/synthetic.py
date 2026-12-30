import sys
import tempfile
from pathlib import Path

import numpy as np
import pandas as pd

WOP_DIR = Path(__file__).resolve().parent.parent
if str(WOP_DIR) not in sys.path:
    sys.path.insert(0, str(WOP_DIR))

import settings  # noqa: E402
from io_data import RouteFile  # noqa: E402
from preprocessing import KT, LocalFrame, prepare_route  # noqa: E402

BERTH = (34.50, 133.735)
SHIP = 'Shin-kyowamaru'


def simulate(legs, heading0=5.0, dt=60, berth=BERTH, stop_min=12, start='2026-01-10 10:00:00', approach=True):
    legs = list(legs)
    if approach:
        legs += [(4, 0.0, 4.0), (2, 0.0, 2.0)]
    legs += [(stop_min, 0.0, 0.0)]
    fine = 1.0
    rate = np.concatenate([np.full(int(m * 60 / fine), r) for m, r, _ in legs])
    speed = np.concatenate([np.full(int(m * 60 / fine), s) for m, _, s in legs])
    heading = heading0 + np.r_[0, np.cumsum(rate / 60 * fine)]
    mid = np.deg2rad((heading[1:] + heading[:-1]) / 2)
    x = np.r_[0, np.cumsum(speed * KT * np.sin(mid) * fine)]
    y = np.r_[0, np.cumsum(speed * KT * np.cos(mid) * fine)]
    k = np.arange(0, len(heading), int(dt / fine))
    speed = np.r_[speed, speed[-1]][k]
    frame = LocalFrame(*berth)
    lon, lat = frame.to_lonlat(x[k] - x[-1], y[k] - y[-1])
    time = pd.Timestamp(start) + pd.to_timedelta(k * fine, unit='s')
    return pd.DataFrame({'time': time, 'lat': lat, 'lon': lon, 'heading': heading[k] % 360, 'speed': speed})


def dm(value, hemisphere):
    degree = int(value)
    return f'{degree}°{(value - degree) * 60:08.5f}’{hemisphere}'


def write_csv(track, path, encoding='cp932'):
    path.parent.mkdir(parents=True, exist_ok=True)
    pd.DataFrame({
        '日付': track['time'].dt.strftime('%Y/%m/%d'), '時刻': track['time'].dt.strftime('%H:%M:%S'),
        '緯度': [v if isinstance(v, str) else dm(v, 'N') for v in track['lat']],
        '経度': [v if isinstance(v, str) else dm(v, 'E') for v in track['lon']],
        'GPS方位': track['heading'], 'ジャイロ方位': track['heading'], 'GPS船速': track['speed'],
        'ログ船速': track['speed'], '風向': 0.0, '風速': 0.0}).to_csv(path, index=False, encoding=encoding)
    return path


def make_cfg(**overrides):
    return settings.make_config(**{'ship_name': SHIP, 'plot_terrain': False, 'dpi': 60, **overrides})


def prepare(track, name='route_beathing', **overrides):
    cfg = make_cfg(**overrides)
    with tempfile.TemporaryDirectory() as folder:
        path = write_csv(track, Path(folder) / f'{name}.csv')
        return prepare_route(RouteFile(name, path, ''), cfg, settings.load_ship(cfg)), cfg


def time_index(track, minutes):
    return int(np.argmin(np.abs((track['time'] - track['time'].iloc[0]).dt.total_seconds() - minutes * 60)))
