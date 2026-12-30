from dataclasses import dataclass, field

import numpy as np
import pandas as pd

from timeline import true_runs

M_PER_DEG = 6371000.0 * np.pi / 180.0


@dataclass
class StopEvent:
    start: int
    end: int
    swing: bool = False
    observed: int = 0
    lat: float = np.nan
    lon: float = np.nan
    heading: float = np.nan
    heading_range: float = np.nan
    mean_speed: float = np.nan
    displacement: float = np.nan
    open_end: bool = False
    coast_distance: float = np.nan
    coast_direction: float = np.nan
    heading_difference: float = np.nan
    near_coast: bool = False
    berth_geometry: bool = False
    berth_possible: bool = False
    stop_type: str = ''
    reason: str = ''
    cluster_id: object = None
    event_id: str = field(default='')

    @property
    def duration(self):
        return self.end - self.start


def to_meters(lat, lon, lat0, lon0):
    return (np.asarray(lon) - lon0) * M_PER_DEG * np.cos(np.deg2rad(lat0)), (np.asarray(lat) - lat0) * M_PER_DEG


def distance_m(lat1, lon1, lat2, lon2):
    x, y = to_meters(lat2, lon2, lat1, lon1)
    return np.hypot(x, y)


def _directions(n):
    a = np.arange(n) * np.pi / n
    return np.vstack([np.cos(a), np.sin(a)])


_DIR_FAST, _DIR_FINE = _directions(16), _directions(90)


def max_displacement(x, y):
    p = np.column_stack([x, y]) @ _DIR_FINE
    return float(np.ptp(p, axis=0).max())


def flag_spikes(lat, lon, threshold_m):
    m_lat = pd.Series(lat).rolling(5, center=True, min_periods=3).median().to_numpy()
    m_lon = pd.Series(lon).rolling(5, center=True, min_periods=3).median().to_numpy()
    d = np.hypot((lat - m_lat) * M_PER_DEG, (lon - m_lon) * M_PER_DEG * np.cos(np.deg2rad(lat)))
    return d > threshold_m


def slow_runs(minute, slow, noise_min, max_gap_min):
    out = []
    breaks = np.flatnonzero(np.diff(minute) > max_gap_min + 1) + 1
    for a, b in zip(np.r_[0, breaks], np.r_[breaks, len(minute)]):
        s = slow[a:b].copy()
        for i, j in true_runs(~s):
            if i > 0 and j < len(s) - 1 and minute[a + j] - minute[a + i] + 1 <= noise_min:
                s[i:j + 1] = True
        out += [(a + i, a + j) for i, j in true_runs(s)]
    return out


def stationary_windows(minute, x, y, limit_m, min_min):
    n, out, s = len(minute), [], 0
    p = np.column_stack([x, y]) @ _DIR_FAST
    while s < n:
        size = 64
        while True:
            w = p[s:s + size]
            over = np.flatnonzero((np.maximum.accumulate(w) - np.minimum.accumulate(w)).max(axis=1) > limit_m)
            if len(over) or s + size >= n:
                break
            size *= 4
        e = s + over[0] - 1 if len(over) else n - 1
        if minute[e] - minute[s] >= min_min and e - s + 1 >= min_min:
            out.append((s, e))
            s = e + 1
        elif e == n - 1:
            break
        else:
            s += 1
    return out


def merge_windows(windows, minute, x, y, distance, gap_min):
    out, base = [], None
    for s, e in windows:
        c = np.median(x[s:e + 1]), np.median(y[s:e + 1])
        if out and minute[s] - minute[out[-1][1]] <= gap_min and np.hypot(c[0] - base[0], c[1] - base[1]) <= distance:
            between = slice(out[-1][1] + 1, s)
            if np.all(np.hypot(x[between] - base[0], y[between] - base[1]) <= 2 * distance):
                out[-1] = (out[-1][0], e)
                continue
        out.append((s, e))
        base = c
    return out


def _find(timeline, obs, spike, speed_kt, limit_m, min_min, merge_m, p, censored):
    lat, lon = timeline['NORTH_LATITUDE_DECIMAL'][obs], timeline['EAST_LONGITUDE_DECIMAL'][obs]
    slow = (timeline['SHIP_SPEED_JUDGE'][obs] < speed_kt) | spike
    gaps_after = np.r_[np.diff(obs) > p.MAX_BRIDGE_GAP_MIN + 1, True]
    found = []
    for a, b in slow_runs(obs, slow, p.STOP_NOISE_MIN, p.MAX_BRIDGE_GAP_MIN):
        ix = np.arange(a, b + 1)
        ix = ix[~spike[ix]]
        if len(ix) == 0:
            continue
        x, y = to_meters(lat[ix], lon[ix], lat[ix[0]], lon[ix[0]])
        minute = obs[ix]
        windows = stationary_windows(minute, x, y, limit_m, min_min)
        if censored and gaps_after[b] and not (windows and windows[-1][1] == len(ix) - 1):
            w = (np.column_stack([x, y]) @ _DIR_FAST)[::-1][:min_min + 1]
            inside = (np.maximum.accumulate(w) - np.minimum.accumulate(w)).max(axis=1) <= limit_m
            k = len(ix) - int(np.argmin(inside) if not inside.all() else len(inside))
            k = max(k, windows[-1][1] + 1 if windows else 0)
            if k < len(ix) and minute[-1] - minute[k] >= p.STOP_CENSORED_MIN_MIN:
                windows.append((k, len(ix) - 1))
        for s, e in merge_windows(windows, minute, x, y, merge_m, p.STOP_MERGE_GAP_MIN):
            found.append((int(minute[s]), int(minute[e])))
    return found


def prepare(timeline, p):
    obs = np.flatnonzero(timeline['OBSERVED'])
    spike = flag_spikes(timeline['NORTH_LATITUDE_DECIMAL'][obs], timeline['EAST_LONGITUDE_DECIMAL'][obs], p.STOP_MAX_DISPLACEMENT_M)
    usable = timeline['OBSERVED'].copy()
    usable[obs[spike]] = False
    timeline['USABLE'] = usable
    return obs, spike


def circular_stats(deg):
    r = np.deg2rad(deg)
    mean = np.rad2deg(np.arctan2(np.sin(r).mean(), np.cos(r).mean())) % 360
    dev = (np.asarray(deg) - mean + 180) % 360 - 180
    return float(mean), float(np.ptp(np.percentile(dev, [5, 95])))


def make_event(timeline, start, end, p, swing=False):
    ix = start + np.flatnonzero(timeline['USABLE'][start:end + 1])
    lat, lon = timeline['NORTH_LATITUDE_DECIMAL'][ix], timeline['EAST_LONGITUDE_DECIMAL'][ix]
    x, y = to_meters(lat, lon, lat[0], lon[0])
    e = StopEvent(int(start), int(end), swing, observed=int(timeline['OBSERVED'][start:end + 1].sum()),
                  lat=float(np.median(lat)), lon=float(np.median(lon)),
                  mean_speed=float(timeline['SHIP_SPEED_JUDGE'][ix].mean()), displacement=max_displacement(x, y))
    g = ix[timeline['GYRO_VALID'][ix]]
    if len(g) >= 3:
        e.heading, e.heading_range = circular_stats(timeline['HEAD_ANGLE_GYRO'][g])
        e.lat = float(np.median(timeline['MS_NORTH_LATITUDE_DECIMAL'][g]))
        e.lon = float(np.median(timeline['MS_EAST_LONGITUDE_DECIMAL'][g]))
    after = timeline['OBSERVED'][end + 1:end + p.MAX_BRIDGE_GAP_MIN + 2]
    e.open_end = not after.any()
    return e


def detect_static(timeline, obs, spike, p):
    found = _find(timeline, obs, spike, p.STOP_SPEED_KT, p.STOP_MAX_DISPLACEMENT_M, p.STOP_MIN_DURATION_MIN,
                  p.STOP_MAX_DISPLACEMENT_M, p, censored=True)
    return [make_event(timeline, s, e, p) for s, e in found]


def is_drifting(timeline, start, end, p):
    if end - start >= p.ANCHOR_MIN_DURATION_MIN:
        return False
    ix = start + np.flatnonzero(timeline['USABLE'][start:end + 1])
    lat, lon = timeline['NORTH_LATITUDE_DECIMAL'][ix], timeline['EAST_LONGITUDE_DECIMAL'][ix]
    x, y = to_meters(lat, lon, lat[0], lon[0])
    spread = max_displacement(x, y)
    return spread > p.SWING_MAX_DISPLACEMENT_M / 2 and np.hypot(x[-1], y[-1]) > p.SWING_MAX_STRAIGHTNESS * spread


def add_swings(timeline, obs, spike, static, p):
    keep = np.ones(len(obs), dtype=bool)
    for e in static:
        if e.near_coast:
            keep[np.searchsorted(obs, e.start):np.searchsorted(obs, e.end, side='right')] = False
    windows = []
    for a, b in true_runs(keep):
        windows += _find(timeline, obs[a:b + 1], spike[a:b + 1], p.SWING_SPEED_KT, p.SWING_MAX_DISPLACEMENT_M,
                         p.SWING_MIN_DURATION_MIN, p.SWING_MAX_DISPLACEMENT_M / 2, p, censored=False)
    offshore = [e for e in static if not e.near_coast]
    groups = []
    for s, e in windows:
        if is_drifting(timeline, s, e, p):
            continue
        inside = [k for k in offshore if k.start <= e and k.end >= s]
        if inside and e - s < p.ANCHOR_MIN_DURATION_MIN:
            continue
        if len(inside) == 1 and inside[0].duration >= 0.8 * (e - s):
            continue
        s, e = min([s] + [k.start for k in inside]), max([e] + [k.end for k in inside])
        if groups and s <= groups[-1][1]:
            groups[-1][1] = max(e, groups[-1][1])
        else:
            groups.append([s, e])
    rest = [k for k in static if k.near_coast or not any(k.start <= e and k.end >= s for s, e in groups)]
    return sorted(rest + [make_event(timeline, s, e, p, swing=True) for s, e in groups], key=lambda k: k.start)
