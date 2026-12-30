from dataclasses import dataclass

import numpy as np
import pandas as pd
from pyproj import CRS, Transformer

from io_data import load_points

from classify_maneuvers import angle_diff

KT = 1852.0 / 3600.0
SCOPE_NOTE = ('DXT切出しCSVは速力が10ktを下回った時点から始まるため沖側の変針を含まない。'
              '錨泊等の停止も着桟として含まれ得る。1分値への整形時に補間された点は完全には識別できない。')


class RouteExcluded(ValueError):
    def __init__(self, reason, report):
        super().__init__(reason)
        self.reason = reason
        self.report = report


@dataclass
class LocalFrame:
    lat0: float
    lon0: float
    berth_x: float = 0.0
    berth_y: float = 0.0
    berth_heading_deg: float = 0.0

    def __post_init__(self):
        crs = CRS.from_proj4(f'+proj=aeqd +lat_0={self.lat0} +lon_0={self.lon0} +datum=WGS84 +units=m +no_defs')
        self._forward = Transformer.from_crs('EPSG:4326', crs, always_xy=True)
        self._inverse = Transformer.from_crs(crs, 'EPSG:4326', always_xy=True)

    def to_xy(self, lon, lat):
        x, y = self._forward.transform(np.asarray(lon, dtype=float), np.asarray(lat, dtype=float))
        x, y = np.asarray(x, dtype=float), np.asarray(y, dtype=float)
        bad = ~(np.isfinite(x) & np.isfinite(y))
        return np.where(bad, np.nan, x), np.where(bad, np.nan, y)

    def to_lonlat(self, x, y):
        return self._inverse.transform(np.asarray(x, dtype=float), np.asarray(y, dtype=float))

    def rotation(self, map_frame='berth'):
        return np.deg2rad(self.berth_heading_deg) if map_frame == 'berth' else 0.0

    def to_map(self, x, y, map_frame='berth'):
        th = self.rotation(map_frame)
        dx, dy = np.asarray(x) - self.berth_x, np.asarray(y) - self.berth_y
        return dx * np.cos(th) - dy * np.sin(th), dx * np.sin(th) + dy * np.cos(th)

    def from_map(self, u, v, map_frame='berth'):
        th = self.rotation(map_frame)
        u, v = np.asarray(u), np.asarray(v)
        return u * np.cos(th) + v * np.sin(th) + self.berth_x, -u * np.sin(th) + v * np.cos(th) + self.berth_y

    def lonlat_to_map(self, lon, lat, map_frame='berth'):
        return self.to_map(*self.to_xy(lon, lat), map_frame)


@dataclass
class Route:
    route_id: str
    points: pd.DataFrame
    frame: LocalFrame
    report: dict


def elapsed_seconds(timestamps):
    return (timestamps - timestamps.iloc[0]).dt.total_seconds().to_numpy()


def flag_gyro_zero(heading, tolerance):
    heading = np.asarray(heading, dtype=float)
    zero = heading == 0.0
    flag = np.zeros(len(heading), dtype=bool)
    reference = np.flatnonzero(np.isfinite(heading) & ~zero)
    if len(reference) == 0:
        return zero.copy()
    for i in np.flatnonzero(zero):
        before, after = reference[reference < i], reference[reference > i]
        if len(before) and len(after):
            a, b = before[-1], after[0]
            expected = heading[a] + angle_diff(heading[b] - heading[a]) * (i - a) / (b - a)
        else:
            expected = heading[before[-1] if len(before) else after[0]]
        flag[i] = abs(angle_diff(expected)) > tolerance
    return flag


def flag_hold(df, t, x, y, ok, min_speed_kt, min_duration_s):
    cols = ['lat_input', 'lon_input', 'heading_deg', 'gps_speed_kt', 'log_speed_kt']
    values, previous = df[cols], df[cols].shift()
    same = ((values == previous) | (values.isna() & previous.isna())).all(axis=1).to_numpy() & ok
    flag = np.zeros(len(df), dtype=bool)
    i = 1
    while i < len(df):
        if not same[i]:
            i += 1
            continue
        a = i - 1
        while i < len(df) and same[i]:
            i += 1
        b = i - 1
        if t[b] - t[a] < min_duration_s:
            continue
        moving = df['gps_speed_kt'].iloc[a] >= min_speed_kt
        if i < len(df) and ok[i]:
            moving |= np.hypot(x[i] - x[a], y[i] - y[a]) / (t[i] - t[a]) / KT >= min_speed_kt
        if moving:
            stamp = df['timestamp'].iloc[a]
            backfilled = stamp.hour == stamp.minute == stamp.second == 0
            flag[a:b] |= backfilled
            flag[a + 1:b + 1] |= not backfilled
    return flag


def flag_position_outliers(t, x, y, ok, max_speed_kt):
    idx = np.flatnonzero(ok)
    flag = np.zeros(len(t), dtype=bool)
    if len(idx) < 3:
        return flag

    def fast(i, j):
        return np.hypot(x[j] - x[i], y[j] - y[i]) / (t[j] - t[i]) / KT > max_speed_kt

    for a, b, c in zip(idx[:-2], idx[1:-1], idx[2:]):
        flag[b] = fast(a, b) and fast(b, c) and not fast(a, c)
    if not flag[idx[1]]:
        flag[idx[0]] = fast(idx[0], idx[1]) and not fast(idx[1], idx[2])
    if not flag[idx[-2]]:
        flag[idx[-1]] = fast(idx[-2], idx[-1]) and not fast(idx[-3], idx[-2])
    return flag


def assign_runs(t, x, y, valid, included, source, cfg):
    dt = np.r_[0.0, np.diff(t)]
    step = np.r_[0.0, np.hypot(np.diff(x), np.diff(y))]
    with np.errstate(divide='ignore', invalid='ignore'):
        jump = step / dt / KT > cfg['max_position_speed_kt']
    previous_valid = np.r_[False, valid[:-1]]
    previous_included = np.r_[included[0], included[:-1]]
    previous_source = np.r_[source[:1], source[:-1]]
    breaks = (dt > cfg['max_gap_s']) | jump | ~valid | ~previous_valid | (included != previous_included) \
        | (source != previous_source)
    return np.cumsum(breaks)


def position_speed(t, x, y, run_id, valid):
    speed = np.full(len(t), np.nan)
    for ix in run_indices(run_id, valid):
        if len(ix) >= 2:
            speed[ix] = np.hypot(np.gradient(x[ix], t[ix]), np.gradient(y[ix], t[ix])) / KT
    return speed


def run_indices(run_id, mask):
    idx = np.flatnonzero(mask)
    if len(idx) == 0:
        return []
    split = np.flatnonzero((np.diff(idx) != 1) | (np.diff(run_id[idx]) != 0)) + 1
    return np.split(idx, split)


def circular_mean_deg(values):
    r = np.deg2rad(np.asarray(values, dtype=float))
    return float(np.rad2deg(np.arctan2(np.sin(r).mean(), np.cos(r).mean())) % 360)


def estimate_berth(x, y, speed, ok, L, cfg):
    idx = np.flatnonzero(ok)
    moving = np.flatnonzero(~(speed[idx] < cfg['berth_speed_kt']))
    tail = idx[moving[-1] + 1:] if len(moving) else idx
    n_slow = len(tail)
    limit = cfg['berth_max_spread_L'] * L
    while len(tail) >= cfg['berth_min_tail_points']:
        bx, by = x[tail].mean(), y[tail].mean()
        spread = np.hypot(x[tail] - bx, y[tail] - by).max()
        if spread <= limit:
            return tail, {'berth_method': 'tail_mean', 'berth_slow_points': n_slow,
                          'berth_tail_points': len(tail), 'berth_spread_m': spread}
        tail = tail[1:]
    return None, {'berth_method': None, 'berth_slow_points': n_slow}


def find_cutoff(t, x, y, ok, bx, by, limit, mode, max_gap_s):
    distance = np.hypot(x - bx, y - by)
    idx = np.flatnonzero(ok)
    inside = distance[idx] <= limit
    entries = np.flatnonzero(inside & ~np.r_[False, inside[:-1]])
    info = {'reentry_count': max(len(entries) - 1, 0), 'cutoff_uncertain': False}
    if len(entries) == 0:
        return distance, None, {**info, 'cutoff_error': 'never_reaches_cutoff'}
    if inside[0] and (mode == 'first_entry' or len(entries) == 1):
        return distance, None, {**info, 'cutoff_error': 'starts_inside_cutoff'}
    n = entries[0] if mode == 'first_entry' else entries[-1]
    k, j = idx[n], idx[n - 1]
    info['cutoff_index'] = int(k)
    included = (np.arange(len(t)) <= k) & ~(distance < limit * (1 - 1e-9))
    info['cutoff_uncertain'] = bool(t[k] - t[j] > max_gap_s)
    if not info['cutoff_uncertain']:
        ax, ay, dx, dy = x[j] - bx, y[j] - by, x[k] - x[j], y[k] - y[j]
        a, b, c = dx * dx + dy * dy, 2 * (ax * dx + ay * dy), ax * ax + ay * ay - limit * limit
        s = float(np.clip((-b - np.sqrt(max(b * b - 4 * a * c, 0.0))) / (2 * a), 0.0, 1.0))
        info.update(cutoff_x_m=x[j] + s * dx, cutoff_y_m=y[j] + s * dy, cutoff_elapsed_s=t[j] + s * (t[k] - t[j]))
    return distance, included, info


def local_polynomial(t, v, window_s, order):
    out = v.copy()
    for i in range(len(t)):
        near = np.abs(t - t[i]) <= window_s / 2
        if near.sum() > order + 1:
            out[i] = np.polyfit(t[near] - t[i], v[near], order)[-1]
    return out


def second_derivative(v, t):
    h1, h2 = t[1:-1] - t[:-2], t[2:] - t[1:-1]
    inner = 2 * ((v[2:] - v[1:-1]) / h2 - (v[1:-1] - v[:-2]) / h1) / (h1 + h2)
    return np.r_[inner[0], inner, inner[-1]]


FEATURES = ('dt_s', 'heading_used_deg', 'rot_raw_deg_min', 'rot_deg_min', 'abs_rot_deg_min', 'cog_deg', 'beta_deg',
            'curvature_1_m', 'abs_curvature_1_m', 'x_used_m', 'y_used_m')


def run_features(t, x, y, heading, cfg):
    n = len(t)
    f = {name: np.full(n, np.nan) for name in FEATURES}
    f['position_speed_kt'] = np.full(n, np.nan)
    f['dt_s'] = np.r_[np.nan, np.diff(t)]
    xs, ys, hs = x, y, heading
    if cfg['smoothing_method'] == 'local_polynomial':
        xs, ys, hs = (local_polynomial(t, v, cfg['smoothing_window_s'], cfg['smoothing_order']) for v in (x, y, heading))
    f['x_used_m'], f['y_used_m'], f['heading_used_deg'] = xs, ys, hs
    if n < 2:
        return f
    f['rot_raw_deg_min'] = np.gradient(heading, t) * 60
    f['rot_deg_min'] = np.gradient(hs, t) * 60
    f['abs_rot_deg_min'] = np.abs(f['rot_deg_min'])
    edge = 2 if n >= 3 else 1
    vx, vy = np.gradient(xs, t, edge_order=edge), np.gradient(ys, t, edge_order=edge)
    speed = np.hypot(vx, vy)
    f['position_speed_kt'] = speed / KT
    usable = (speed / KT >= cfg['min_cog_speed_kt']) & (speed * np.gradient(t) >= cfg['min_cog_distance_m']) & (speed > 0)
    f['cog_deg'] = np.where(usable, np.rad2deg(np.arctan2(vx, vy)) % 360, np.nan)
    f['beta_deg'] = angle_diff(hs - f['cog_deg'])
    if n >= 3:
        ax, ay = second_derivative(xs, t), second_derivative(ys, t)
        np.divide(vy * ax - vx * ay, speed ** 3, out=f['curvature_1_m'], where=usable)
        f['abs_curvature_1_m'] = np.abs(f['curvature_1_m'])
    return f


def unwrap_valid(heading, valid):
    out = np.full(len(heading), np.nan)
    if valid.any():
        out[valid] = np.rad2deg(np.unwrap(np.deg2rad(heading[valid])))
    return out


def choose_speed_source(ship, gps, x, y, ok, L):
    if ship.speed_source in ('POSITION', 'LOG'):
        note = 'ログ船速は対地速力ではないため位置から算出' if ship.speed_source == 'LOG' else 'ships.pyの設定'
        return 'POSITION', note
    finite = gps[np.isfinite(gps)]
    moved = ok.any() and np.hypot(np.ptp(x[ok]), np.ptp(y[ok])) > L
    if len(finite) == 0 or (finite.max() <= 0.05 and moved):
        return 'POSITION', 'GPS船速が全て0または欠測のため位置から算出'
    return 'GPS', 'ships.pyの設定'


def prepare_route(route_file, cfg, ship):
    L = ship.Lpp
    df, report = load_points(route_file.path, cfg)
    report = {'ship_name': ship.name, 'route_id': route_file.route_id, 'status': 'excluded', 'reason': '', **report,
              'duplicate_files': ';'.join(p.name for p in route_file.duplicates), 'L_m': L,
              'cutoff_distance_m': cfg['cutoff_multiple_L'] * L, 'position_reference': cfg['position_reference'],
              'scope_note': SCOPE_NOTE}

    def exclude(reason):
        raise RouteExcluded(reason, {**report, 'reason': reason})

    if len(df) < cfg['min_classified_points']:
        exclude('too_few_rows')
    t = elapsed_seconds(df['timestamp'])
    dt = np.diff(t)
    report.update(start_time=df['timestamp'].iloc[0], end_time=df['timestamp'].iloc[-1],
                  sampling_median_s=np.median(dt), sampling_max_s=dt.max(),
                  long_gap_count=int((dt > cfg['max_gap_s']).sum()))

    heading = df['heading_deg'].to_numpy(dtype=float)
    lat, lon = df['lat_input'].to_numpy(dtype=float), df['lon_input'].to_numpy(dtype=float)
    zero = flag_gyro_zero(heading, cfg['gyro_zero_tolerance_deg']) if cfg['detect_gyro_zero'] \
        else np.zeros(len(df), dtype=bool)
    if cfg['position_reference'] == 'midship' and cfg['input_position_reference'] == 'gps_antenna':
        from input_data import GET_MIDSHIP_LATLONG
        usable = np.where(zero, np.nan, heading)
        lat, lon = GET_MIDSHIP_LATLONG(lat, lon, usable, L, ship.B, ship.X_gps, ship.Y_gps)
    df['lat'], df['lon'] = lat, lon
    located = np.isfinite(lat) & np.isfinite(lon)
    report['invalid_position_rows'] = int((~located).sum())
    report['invalid_heading_rows'] = int((~np.isfinite(heading)).sum())
    if located.sum() < cfg['min_classified_points']:
        exclude('no_valid_position')

    frame = LocalFrame(float(np.median(lat[located])), float(np.median(lon[located])))
    x, y = frame.to_xy(lon, lat)
    located &= np.isfinite(x) & np.isfinite(y)
    hold = flag_hold(df, t, x, y, located, cfg['min_cog_speed_kt'], cfg['hold_min_duration_s']) if cfg['detect_hold'] \
        else np.zeros(len(df), dtype=bool)
    outlier = flag_position_outliers(t, x, y, located & ~hold, cfg['max_position_speed_kt'])
    position_ok = located & ~hold & ~outlier
    valid = position_ok & np.isfinite(heading) & ~zero
    report.update(gyro_zero_suspected_rows=int(zero.sum()), hold_suspected_rows=int(hold.sum()),
                  position_outlier_rows=int(outlier.sum()))

    gps = df['gps_speed_kt'].to_numpy(dtype=float)
    source, note = choose_speed_source(ship, gps, x, y, position_ok, L)
    report.update(speed_source=source, speed_source_note=note)
    everything = np.ones(len(df), dtype=bool)
    no_source = np.zeros(len(df), dtype=int)
    track_runs = assign_runs(t, x, y, position_ok, everything, no_source, cfg)
    track_speed = position_speed(t, x, y, track_runs, position_ok)

    tail, berth = estimate_berth(x, y, gps if source == 'GPS' else track_speed, position_ok, L, cfg)
    override = cfg['berth_override'].get(route_file.route_id)
    if override is not None:
        bx, by = (float(v) for v in frame.to_xy(override[1], override[0]))
        berth['berth_method'] = 'manual_override'
    elif tail is not None:
        bx, by = x[tail].mean(), y[tail].mean()
    elif cfg['berth_fallback'] == 'last_point' and position_ok.any():
        last = np.flatnonzero(position_ok)[-1]
        bx, by = x[last], y[last]
        berth['berth_method'] = 'last_point_fallback'
    else:
        report.update(berth)
        exclude('no_stable_berth_tail')
    heading_ok = np.isfinite(heading) & ~zero
    berth_rows = tail[heading_ok[tail]] if tail is not None else np.array([], dtype=int)
    if len(berth_rows) == 0:
        berth_rows = np.flatnonzero(heading_ok)[-1:]
    if len(berth_rows) == 0:
        report.update(berth)
        exclude('no_valid_heading')
    psi = circular_mean_deg(heading[berth_rows])
    frame = LocalFrame(frame.lat0, frame.lon0, float(bx), float(by), psi)
    berth_lon, berth_lat = frame.to_lonlat(bx, by)
    report.update(berth, berth_lat=float(berth_lat), berth_lon=float(berth_lon), berth_heading_deg=psi,
                  projection_lat0=frame.lat0, projection_lon0=frame.lon0)

    distance, included, cutoff = find_cutoff(t, x, y, position_ok, bx, by, report['cutoff_distance_m'],
                                             cfg['cutoff_crossing'], cfg['max_gap_s'])
    error = cutoff.pop('cutoff_error', None)
    report.update(cutoff)
    if error:
        exclude(error)
    if 'cutoff_x_m' in cutoff:
        cut_lon, cut_lat = frame.to_lonlat(cutoff['cutoff_x_m'], cutoff['cutoff_y_m'])
        report.update(cutoff_lat=float(cut_lat), cutoff_lon=float(cut_lon),
                      cutoff_time=df['timestamp'].iloc[0] + pd.to_timedelta(cutoff['cutoff_elapsed_s'], unit='s'))

    run_id = assign_runs(t, x, y, valid, included, pd.factorize(df['heading_source'])[0], cfg)
    df['x_m'], df['y_m'] = x, y
    df['x_berth_m'], df['y_berth_m'] = frame.to_map(x, y)
    df['elapsed_s'] = t
    df['distance_to_berth_m'], df['distance_L'] = distance, distance / L
    df['heading_unwrapped_deg'] = unwrap_valid(heading, heading_ok)
    unwrapped = df['heading_unwrapped_deg'].to_numpy()
    df['position_speed_kt'] = track_speed
    for name in FEATURES:
        df[name] = np.nan
    computed = np.zeros(len(df), dtype=bool)
    for ix in run_indices(run_id, valid):
        features = run_features(t[ix], x[ix], y[ix], unwrapped[ix], cfg)
        for name, values in features.items():
            df.loc[df.index[ix], name] = values
        computed[ix] = len(ix) >= 2
    pos_speed = df['position_speed_kt'].to_numpy()
    speed = gps if source == 'GPS' else pos_speed
    df['speed_kt'], df['speed_source'] = speed, source

    reason = np.full(len(df), '', dtype=object)
    slow = (speed < cfg['min_cog_speed_kt']) | (pos_speed < cfg['min_cog_speed_kt'])
    for mask, name in ((slow, 'low_speed'), (~np.isfinite(speed), 'invalid_speed'), (~computed, 'isolated_point'),
                       (hold, 'hold_suspected'), (outlier, 'position_outlier'), (zero, 'gyro_zero_suspected'),
                       (~np.isfinite(heading), 'invalid_heading'), (~located, 'invalid_position'),
                       (~included, 'beyond_cutoff')):
        reason[mask] = name
    df['position_ok'] = position_ok
    df['included'], df['unknown_reason'] = included, reason
    df['classifiable'] = reason == ''
    df['run_id'] = run_id
    df['point_index'] = np.arange(len(df))
    df['ship_name'], df['route_id'] = ship.name, route_file.route_id
    df['source_file'], df['position_reference'] = report['source_file'], cfg['position_reference']
    report.update(included_points=int(included.sum()), classifiable_points=int(df['classifiable'].sum()),
                  unknown_points=int((included & (reason != '')).sum()),
                  entry_speed_kt=float(speed[0]))
    if df['classifiable'].sum() < cfg['min_classified_points']:
        exclude('too_few_classifiable_points')
    report['status'] = 'ok'
    keys = ['ship_name', 'route_id', 'run_id', 'point_index', 'source_row', 'timestamp']
    df = df[keys + [c for c in df.columns if c not in keys]]
    return Route(route_file.route_id, df, frame, report)
