import numpy as np

from stop_detection import to_meters


class CoastIndex:
    STEP  = 0.02
    TILES = ((0.03, 1500.0), (0.3, 20000.0))

    def __init__(self, iter_curves=None):
        if iter_curves is None:
            from terrain import iter_curves
        self._iter_curves = iter_curves
        self._cache = {}

    def _segments(self, lat, lon, half):
        i, j = round(lat / self.STEP), round(lon / self.STEP)
        key = (i, j, half)
        if key not in self._cache:
            box = (i * self.STEP - half, i * self.STEP + half, j * self.STEP - half, j * self.STEP + half)
            parts = [np.column_stack([b[:-1], a[:-1], b[1:], a[1:]]) for a, b in self._iter_curves(*box)]
            s = np.concatenate(parts) if parts else np.empty((0, 4))
            on_edge = np.zeros(len(s), dtype=bool)
            for c, v in ((0, box[0]), (0, box[1]), (1, box[2]), (1, box[3])):
                on_edge |= (np.abs(s[:, c] - v) < 1e-9) & (np.abs(s[:, c + 2] - v) < 1e-9)
            self._cache[key] = s[~on_edge]
        return self._cache[key]

    def _local(self, lat, lon, half):
        s = self._segments(lat, lon, half)
        ax, ay = to_meters(s[:, 0], s[:, 1], lat, lon)
        bx, by = to_meters(s[:, 2], s[:, 3], lat, lon)
        return np.column_stack([ax, ay]), np.column_stack([bx - ax, by - ay])

    def nearest(self, lat, lon):
        for half, reach in self.TILES:
            a, d = self._local(lat, lon, half)
            if len(a) == 0:
                continue
            t = np.clip(-(a * d).sum(axis=1) / np.maximum((d * d).sum(axis=1), 1e-12), 0, 1)
            q = a + t[:, None] * d
            r = np.hypot(q[:, 0], q[:, 1])
            k = int(np.argmin(r))
            if r[k] <= reach:
                return float(r[k]), q[k]
        return np.nan, None

    def direction(self, lat, lon, point, radius):
        a, d = self._local(lat, lon, self.TILES[0][0])
        f = a - point
        A = (d * d).sum(axis=1)
        ok = A > 1e-12
        f, d, A = f[ok], d[ok], A[ok]
        B, C = (f * d).sum(axis=1), (f * f).sum(axis=1) - radius ** 2
        D = B * B - A * C
        hit = D > 0
        root = np.sqrt(D[hit])
        t0, t1 = np.clip((-B[hit] - root) / A[hit], 0, 1), np.clip((-B[hit] + root) / A[hit], 0, 1)
        w = (t1 - t0) * np.sqrt(A[hit])
        if w.sum() <= 0:
            return np.nan, 0.0
        th = 2 * np.arctan2(d[hit, 0], d[hit, 1])
        c, s = (w * np.cos(th)).sum() / w.sum(), (w * np.sin(th)).sum() / w.sum()
        return float(np.rad2deg(np.arctan2(s, c)) / 2 % 180), float(np.hypot(c, s))


def axial_difference(a, b):
    return abs((a - b + 90) % 180 - 90)


def measure_coast(event, coast, ship, p):
    event.coast_distance, point = coast.nearest(event.lat, event.lon)
    event.near_coast = bool(event.coast_distance <= ship.B / 2 + p.BERTH_DISTANCE_TOLERANCE_M)
    if not event.near_coast:
        return
    for radius in (ship.Lpp / 2, ship.Lpp / 4):
        direction, consistency = coast.direction(event.lat, event.lon, point, radius)
        if consistency >= p.COAST_MIN_CONSISTENCY:
            event.coast_direction = direction
            break
    if np.isfinite(event.coast_direction) and np.isfinite(event.heading):
        event.heading_difference = axial_difference(event.heading, event.coast_direction)
        event.berth_geometry = not event.swing and event.heading_difference <= p.BERTH_HEADING_TOLERANCE_DEG


def classify(event, p):
    e, minutes = event, event.observed

    def result(stop_type, reason, possible=False):
        e.stop_type, e.reason, e.berth_possible = stop_type, reason, possible

    if not np.isfinite(e.coast_distance):
        if minutes < p.WAITING_MAX_DURATION_MIN:
            return result('waiting', '海岸線から十分離れた短時間の停止')
    elif e.near_coast and not e.swing:
        if not np.isfinite(e.heading):
            return result('unknown', '岸壁に近いが、ジャイロ方位が欠測', True)
        if not np.isfinite(e.coast_direction):
            return result('unknown', '岸壁に近いが、海岸線の方向が安定して求まらない', True)
        if e.berth_geometry:
            if minutes >= p.BERTH_MIN_DURATION_MIN:
                return result('berthed', '岸壁に近く、海岸線に平行で、十分な時間停止', True)
            cause = 'データが途切れ' if e.open_end else ''
            return result('unknown', f'岸壁に近く平行だが、{cause}停止時間が着桟の確定に足りない', True)
        if minutes < p.WAITING_MAX_DURATION_MIN:
            return result('waiting', '岸壁に近いが、海岸線に平行でない短時間の停止')
        return result('unknown', '岸壁に近く長時間停止しているが、海岸線に平行でない', True)
    elif minutes < p.WAITING_MAX_DURATION_MIN:
        if e.open_end:
            return result('unknown', '岸壁から離れた停止中にデータが途切れた')
        return result('waiting', '岸壁から離れた短時間の停止')

    swinging = e.swing or e.displacement > p.STOP_MAX_DISPLACEMENT_M \
        or (np.isfinite(e.heading_range) and e.heading_range >= p.ANCHOR_MIN_HEADING_RANGE_DEG)
    if not swinging:
        return result('unknown', '岸壁から離れて長時間停止し、振れ回りがない（錨泊・桟橋・シーバースを区別できない）', True)
    if minutes >= p.ANCHOR_MIN_DURATION_MIN:
        return result('anchoring', '岸壁から離れて長時間停止し、振れ回りがある')
    return result('unknown', '振れ回りはあるが、錨泊と長めの待機を区別できない')


def cluster_stops(events, p):
    if not events:
        return
    from sklearn.cluster import DBSCAN
    points = np.deg2rad([[e.lat, e.lon] for e in events])
    labels = DBSCAN(eps=p.CLUSTER_EPS_M / 6371000.0, min_samples=p.CLUSTER_MIN_SAMPLES, metric='haversine',
                    algorithm='ball_tree').fit_predict(points)
    for e, k in zip(events, labels):
        e.cluster_id = int(k)
