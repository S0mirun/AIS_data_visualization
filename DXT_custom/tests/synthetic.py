import sys
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pandas as pd

DXT_DIR = Path(__file__).resolve().parent.parent
if str(DXT_DIR) not in sys.path:
    sys.path.insert(0, str(DXT_DIR))

import config  # noqa: E402
from ships import ShipStatus  # noqa: E402
from stop_classification import CoastIndex  # noqa: E402
from stop_detection import M_PER_DEG  # noqa: E402
from voyage_extraction import ANALYZE  # noqa: E402

LAT0, LON0 = 39.75, 140.06
KT = 1852.0 / 60.0
SHIP = ShipStatus('TEST', {'data_dir': '', 'L': 103.8, 'B': 16.0, 'X_gps': 8.0, 'Y_gps': 51.9})


def to_latlon(x, y, lat0=LAT0, lon0=LON0):
    return lat0 + np.asarray(y) / M_PER_DEG, lon0 + np.asarray(x) / M_PER_DEG / np.cos(np.deg2rad(lat0))


def quay(*box):
    y = np.arange(-3000.0, 3001.0, 100.0)
    lat, lon = to_latlon(np.zeros(len(y)), y)
    return [(lon, lat)]


def params(**overrides):
    values = {k: v for k, v in vars(config).items() if k.isupper()}
    return SimpleNamespace(**{**values, **overrides})


class Track:
    def __init__(self, x, y, start='2026-01-10 00:00', seed=0):
        self.x, self.y, self.h, self.u = [float(x)], [float(y)], [90.0], [0.0]
        self.t0 = pd.Timestamp(start)
        self.rng = np.random.default_rng(seed)

    @property
    def now(self):
        return len(self.x) - 1

    def _add(self, x, y, h, u):
        self.x.append(float(x)); self.y.append(float(y)); self.h.append(h % 360); self.u.append(u)

    def go(self, x, y, kt):
        dx, dy = x - self.x[-1], y - self.y[-1]
        n = max(int(np.ceil(np.hypot(dx, dy) / (kt * KT))), 1)
        x0, y0 = self.x[-1], self.y[-1]
        speed = np.hypot(dx, dy) / n / KT
        for i in range(1, n + 1):
            self._add(x0 + dx * i / n, y0 + dy * i / n, np.rad2deg(np.arctan2(dx, dy)), speed)
        return self

    def stay(self, minutes, heading):
        x, y = self.x[-1], self.y[-1]
        for _ in range(minutes):
            self._add(x, y, heading, 0.0)
        return self

    def swing(self, minutes, radius=90.0, period=200.0):
        cx, cy = self.x[-1], self.y[-1] + radius
        for i in range(1, minutes + 1):
            a = np.deg2rad(70) * np.sin(2 * np.pi * i / period)
            step = np.deg2rad(70) * 2 * np.pi / period * radius
            self._add(cx + radius * np.sin(a), cy - radius * np.cos(a), np.rad2deg(-a), step / KT)
        return self

    def timeline(self, off=(), noise=1.5):
        lead = self.t0.hour * 60 + self.t0.minute
        n = int(np.ceil((lead + len(self.x)) / 1440) * 1440)
        pad = lambda v: np.r_[np.full(lead, v[0]), v, np.full(n - lead - len(v), v[-1])]
        k = len(self.x)
        x, y = np.array(self.x) + self.rng.normal(0, noise, k), np.array(self.y) + self.rng.normal(0, noise, k)
        lat, lon = to_latlon(pad(x), pad(y))
        heading = pad(np.array(self.h) + self.rng.normal(0, .3, k)) % 360
        speed = np.abs(pad(np.array(self.u) + self.rng.normal(0, .05, k)))
        observed = np.zeros(n, dtype=bool)
        observed[lead:lead + k] = True
        tl = {'TIME': pd.date_range(self.t0.normalize(), periods=n, freq='1min'),
              'NORTH_LATITUDE_DECIMAL': lat, 'EAST_LONGITUDE_DECIMAL': lon,
              'MS_NORTH_LATITUDE_DECIMAL': lat.copy(), 'MS_EAST_LONGITUDE_DECIMAL': lon.copy(),
              'HEAD_ANGLE_GPS': heading.copy(), 'HEAD_ANGLE_GYRO': heading,
              'SHIP_SPEED_GPS': speed, 'SHIP_SPEED_LOG': speed.copy(), 'SHIP_SPEED_JUDGE': speed.copy(),
              'WIND_DIRECTION_DEG': np.zeros(n), 'WIND_VELOCITY_MPS': np.zeros(n)}
        for a, b in off:
            a, b = a + lead, b + lead
            observed[a:b + 1] = False
            for key, v in tl.items():
                if key != 'TIME':
                    v[a:b + 1] = v[a - 1]
        tl['OBSERVED'], tl['GYRO_VALID'] = observed, observed.copy()
        return tl


def analyze(track, off=(), edit=None, ship=SHIP, coast=quay, **overrides):
    tl = track.timeline(off)
    if edit:
        edit(tl)
    events, voyages = ANALYZE(tl, params(**overrides), ship, CoastIndex(coast))
    return tl, events, voyages
