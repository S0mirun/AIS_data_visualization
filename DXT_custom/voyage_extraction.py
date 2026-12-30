from dataclasses import dataclass, field

import numpy as np
import pandas as pd

from stop_classification import classify, measure_coast
from stop_detection import add_swings, detect_static, distance_m, prepare
from timeline import true_runs

ANCHORAGE, DIRECT, SHIFT, PORT, UNDETERMINED = 'anchorage_arrival', 'direct_arrival', 'shift', 'port_to_port', 'undetermined'


@dataclass
class Berth:
    events: list

    @property
    def start(self):
        return self.events[0].start

    @property
    def end(self):
        return self.events[-1].end

    @property
    def main(self):
        return max(self.events, key=lambda e: e.observed)

    @property
    def lat(self):
        return self.main.lat

    @property
    def lon(self):
        return self.main.lon

    @property
    def confirmed(self):
        return self.main.stop_type == 'berthed'


@dataclass
class Voyage:
    berth: Berth
    berthing: int
    start: int
    end: int
    voyage_type: str
    origin: object = None
    departure: object = None
    waiting: int = 0
    unknown: int = 0
    missing_min: int = 0
    truncated: bool = False
    note: str = ''
    files: list = field(default_factory=list)

    @property
    def confirmed(self):
        return self.berth.confirmed


def detect_and_classify(timeline, p, ship, coast):
    obs, spike = prepare(timeline, p)
    static = detect_static(timeline, obs, spike, p)
    for e in static:
        measure_coast(e, coast, ship, p)
    events = add_swings(timeline, obs, spike, static, p)
    for e in events:
        if e.swing:
            measure_coast(e, coast, ship, p)
        classify(e, p)
        e.event_id = 'S' + timeline['TIME'][e.start].strftime('%Y%m%d_%H%M')
    return events


def max_excursion(timeline, start, end, lat, lon):
    ix = start + np.flatnonzero(timeline['USABLE'][start:end + 1])
    if len(ix) == 0:
        return 0.0
    return float(distance_m(lat, lon, timeline['MS_NORTH_LATITUDE_DECIMAL'][ix], timeline['MS_EAST_LONGITUDE_DECIMAL'][ix]).max())


def group_berths(timeline, events, p):
    berths = []
    for e in events:
        if not e.berth_possible:
            continue
        last = berths[-1].events[-1] if berths else None
        if last is not None and last.berth_geometry and e.berth_geometry \
                and distance_m(last.lat, last.lon, e.lat, e.lon) <= p.SAME_BERTH_DISTANCE_M \
                and max_excursion(timeline, last.end, e.start, last.lat, last.lon) <= p.SAME_BERTH_MAX_EXCURSION_M:
            berths[-1].events.append(e)
        else:
            berths.append(Berth([e]))
    for b in berths:
        total = sum(e.observed for e in b.events)
        if len(b.events) > 1 and (b.confirmed or total >= p.BERTH_MIN_DURATION_MIN):
            for e in b.events:
                if e.stop_type != 'berthed':
                    e.stop_type, e.reason = 'berthed', '同じバースでの前後の停止と合わせて着桟と判定'
    return berths


def is_shift(timeline, origin, berth, p):
    return berth.start - origin.end <= p.SHIFT_MAX_DURATION_MIN \
        and distance_m(origin.lat, origin.lon, berth.lat, berth.lon) <= p.SHIFT_MAX_DISTANCE_M \
        and max_excursion(timeline, origin.end, berth.start, origin.lat, origin.lon) <= p.SHIFT_MAX_DISTANCE_M


def build_voyage(timeline, berth, events, berths, gaps, p):
    n, t = len(timeline['TIME']), berth.start
    origins = [e for e in events if e.stop_type == 'anchoring' and e.end < t] + [b for b in berths if b.confirmed and b.end < t]
    origin = max(origins, key=lambda o: o.end, default=None)
    kind = None
    if origin is not None:
        recent = t - origin.end <= p.DIRECT_ARRIVAL_LOOKBACK_MIN
        if isinstance(origin, Berth):
            kind = SHIFT if is_shift(timeline, origin, berth, p) else PORT if recent else None
        else:
            kind = ANCHORAGE if recent else None
    if kind is None:
        origin, kind = None, DIRECT
    departure = origin.end if origin is not None else None
    wanted = departure - p.PRE_DEPARTURE_MARGIN_MIN if origin is not None else t - p.DIRECT_ARRIVAL_LOOKBACK_MIN
    start, stop = max(wanted, 0), min(t + p.POST_BERTHING_MARGIN_MIN, n - 1)
    notes = []

    before = [b for a, b in gaps if a < t and b >= start]
    if before:
        start = max(before) + 1
        notes.append('着桟前に長い欠測があり、その後から切り出した')
        if departure is None or start > departure:
            origin, departure, kind = None, None, UNDETERMINED
    after = [a for a, b in gaps if a > t and a <= stop]
    if after:
        stop = min(after) - 1
        notes.append('着桟後のデータが途中で途切れている')
    if wanted < 0:
        notes.append('必要な過去のデータが存在しない')
        if departure is None:
            kind = UNDETERMINED
    if t + p.POST_BERTHING_MARGIN_MIN > n - 1:
        notes.append('着桟後のデータが足りない')

    inner = [e for e in events if e.start < t and e.end >= (departure + 1 if departure is not None else start)]
    unknown = sum(e.stop_type == 'unknown' for e in inner)
    if unknown:
        kind = UNDETERMINED
        notes.append('途中に種類を判定できない停止がある')
    return Voyage(berth, t, start, stop, kind, origin, departure, sum(e.stop_type == 'waiting' for e in inner), unknown,
                  int((~timeline['OBSERVED'][start:stop + 1]).sum()), bool(start > wanted or stop < t + p.POST_BERTHING_MARGIN_MIN),
                  '; '.join(notes))


def ANALYZE(timeline, p, ship, coast):
    events = detect_and_classify(timeline, p, ship, coast)
    berths = group_berths(timeline, events, p)
    missing = true_runs(~timeline['OBSERVED'])
    gaps = [(int(a), int(b)) for a, b in missing if b - a + 1 > p.MAX_BRIDGE_GAP_MIN]
    voyages = [build_voyage(timeline, b, events, berths, gaps, p) for b in berths if b.confirmed]
    for b in reversed([b for b in berths if not b.confirmed]):
        if not any(v.start <= b.start < v.berthing for v in voyages):
            voyages.append(build_voyage(timeline, b, events, berths, gaps, p))
    return events, sorted(voyages, key=lambda v: v.berthing)


def REST_TABLE(timeline, events):
    return pd.DataFrame({
        'date'      : pd.DatetimeIndex([timeline['TIME'][e.start] for e in events]),
        'Latitude'  : np.array([e.lat for e in events], dtype=float),
        'Longitude' : np.array([e.lon for e in events], dtype=float),
        'time[min]' : np.array([e.end - e.start + 1 for e in events], dtype=int),
        'Psi[rad]'  : np.array([e.heading for e in events], dtype=float),
        'stop_type' : [e.stop_type for e in events],
        'event_id'  : [e.event_id for e in events]})


def STOP_TABLE(timeline, events, ship_name, berth_name):
    T = timeline['TIME']
    return pd.DataFrame([{
        'event_id': e.event_id, 'ship_name': ship_name, 'start_time': T[e.start], 'end_time': T[e.end],
        'duration_min': e.duration, 'observed_min': e.observed, 'latitude': e.lat, 'longitude': e.lon,
        'heading_deg': e.heading, 'heading_range_deg': e.heading_range, 'mean_speed_kt': e.mean_speed,
        'max_displacement_m': e.displacement, 'distance_to_coast_m': e.coast_distance,
        'coast_direction_deg': e.coast_direction, 'heading_difference_deg': e.heading_difference,
        'stop_type': e.stop_type, 'berth_possible': e.berth_possible, 'cluster_id': e.cluster_id,
        'valid_data_ratio': e.observed / (e.duration + 1), 'data_ended': e.open_end,
        'known_berth': berth_name(e.lat, e.lon), 'judgment_reason': e.reason} for e in events],
        columns=['event_id', 'ship_name', 'start_time', 'end_time', 'duration_min', 'observed_min', 'latitude', 'longitude',
                 'heading_deg', 'heading_range_deg', 'mean_speed_kt', 'max_displacement_m', 'distance_to_coast_m',
                 'coast_direction_deg', 'heading_difference_deg', 'stop_type', 'berth_possible', 'cluster_id',
                 'valid_data_ratio', 'data_ended', 'known_berth', 'judgment_reason'])


def VOYAGE_TABLE(timeline, voyages, ship_name, port_name):
    T = timeline['TIME']
    return pd.DataFrame([{
        'voyage_id': 'V' + T[v.berthing].strftime('%Y%m%d_%H%M'), 'ship_name': ship_name,
        'port_name': port_name(v.berth.lat, v.berth.lon), 'voyage_type': v.voyage_type,
        'confidence': 'confirmed' if v.confirmed else 'ambiguous',
        'start_stop_event_id': '' if v.origin is None else (v.origin.events[-1] if isinstance(v.origin, Berth) else v.origin).event_id,
        'end_stop_event_id': v.berth.events[0].event_id,
        'departure_time': T[v.departure] if v.departure is not None else pd.NaT, 'berthing_time': T[v.berthing],
        'csv_start_time': T[v.start], 'csv_end_time': T[v.end], 'waiting_event_count': v.waiting,
        'unknown_event_count': v.unknown, 'has_missing_data': v.missing_min > 0, 'missing_min': v.missing_min,
        'is_truncated': v.truncated, 'note': v.note, 'output_filename': ';'.join(v.files)} for v in voyages],
        columns=['voyage_id', 'ship_name', 'port_name', 'voyage_type', 'confidence', 'start_stop_event_id', 'end_stop_event_id',
                 'departure_time', 'berthing_time', 'csv_start_time', 'csv_end_time', 'waiting_event_count',
                 'unknown_event_count', 'has_missing_data', 'missing_min', 'is_truncated', 'note', 'output_filename'])
