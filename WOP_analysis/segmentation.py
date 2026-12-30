from dataclasses import dataclass, field

import numpy as np
import pandas as pd

from preprocessing import run_indices

from classify_maneuvers import fit_hmm, make_runs_from_labels

KEEP = 'course_keeping'
TURN = 'course_alteration'
UNKNOWN = 'unknown'
OUTSIDE = 'out_of_range'


@dataclass
class MethodResult:
    method: str
    points: pd.DataFrame
    segments: pd.DataFrame
    candidates: pd.DataFrame
    log: pd.DataFrame
    status: str = 'ok'
    message: str = ''
    extras: dict = field(default_factory=dict)


def route_slices(points):
    route = points['route_id'].to_numpy()
    starts = np.r_[0, np.flatnonzero(route[1:] != route[:-1]) + 1]
    return list(zip(starts, np.r_[starts[1:], len(points)]))


def sequences(points, usable):
    run_id = points['run_id'].to_numpy()
    out = []
    for a, b in route_slices(points):
        out.extend(ix + a for ix in run_indices(run_id[a:b], usable[a:b]))
    return out


def base_labels(points):
    return np.where(points['included'].to_numpy(), UNKNOWN, OUTSIDE).astype(object)


def threshold_labels(points, column, start, end, missing_reason):
    values = points[column].to_numpy(dtype=float)
    classifiable = points['classifiable'].to_numpy()
    usable = classifiable & np.isfinite(values)
    labels, reasons = base_labels(points), points['unknown_reason'].to_numpy(dtype=object).copy()
    reasons[classifiable & ~usable] = missing_reason
    for ix in sequences(points, usable):
        turning = False
        for i in ix:
            turning = values[i] >= (end if turning else start)
            labels[i] = TURN if turning else KEEP
    return labels, reasons


def classify_threshold(points, cfg, column, key, end_key, missing_reason):
    start = cfg[key]
    end = cfg[end_key] if cfg['hysteresis'] else start
    return (*threshold_labels(points, column, start, end, missing_reason), 'ok', '', {})


def classify_hmm(points, cfg):
    values = points['abs_rot_deg_min'].to_numpy(dtype=float)
    usable = points['classifiable'].to_numpy() & np.isfinite(values)
    labels, reasons = base_labels(points), points['unknown_reason'].to_numpy(dtype=object).copy()
    extras = {}

    def failed(message):
        reasons[usable] = 'hmm_not_fitted'
        return labels, reasons, 'failed', message, extras

    blocks = sequences(points, usable)
    if not blocks:
        return failed('分類可能な点がありません')
    order = np.concatenate(blocks)
    lengths = [len(ix) for ix in blocks]
    raw = values[order, None]
    mean, scale = (raw.mean(), raw.std()) if cfg['hmm_standardize'] else (0.0, 1.0)
    if not scale > 0:
        return failed('|ROT| が一定のため2状態を推定できません')
    z = (raw - mean) / scale
    hmm_cfg = {**{k: cfg[k] for k in ('hmm_covariance', 'hmm_n_iter', 'hmm_restarts', 'hmm_tol', 'seed')},
               'n_states_hmm': cfg['hmm_n_states']}
    try:
        states, model, scores = fit_hmm(z, lengths, hmm_cfg)
        posterior = model.predict_proba(z, lengths)
    except (ValueError, RuntimeError, FloatingPointError, np.linalg.LinAlgError) as exc:
        return failed(f'HMMの学習に失敗しました: {exc}')

    history = list(model.monitor_.history)
    converged = len(history) >= 2 and history[-1] - history[-2] < cfg['hmm_tol']
    scores = scores.drop(columns='converged', errors='ignore')
    scores['selected'] = scores['seed'] == model.random_state
    scores['selected_converged'] = np.where(scores['selected'], converged, None)
    scores['n_sequences'], scores['n_points'] = len(lengths), len(z)
    means = model.means_[:, 0] * scale + mean
    variances = np.array([np.diag(c)[0] if np.ndim(c) == 2 else np.ravel(c)[0] for c in model.covars_]) * scale ** 2
    keep_state = int(np.argmin(means))
    names = [KEEP if i == keep_state else TURN for i in range(2)]
    counts = np.bincount(states, minlength=2)
    extras.update(
        training_scores=scores,
        state_means=pd.DataFrame({'state_id': range(2), 'label': names, 'mean_abs_rot_deg_min': means,
                                  'std_abs_rot_deg_min': np.sqrt(variances), 'initial_probability': model.startprob_,
                                  'n_points': counts, 'standardize_mean': mean, 'standardize_scale': scale}),
        transition_matrix=pd.DataFrame(model.transmat_, columns=[f'to_{n}' for n in names]).assign(from_state=names)
        [['from_state'] + [f'to_{n}' for n in names]])
    if not converged:
        return failed(f'EMが {cfg["hmm_n_iter"]} 回以内に収束しませんでした')
    if counts.min() < cfg['hmm_min_state_points']:
        return failed(f'一方の状態の点数が不足しています: {counts.tolist()}')
    if np.ptp(means) < cfg['hmm_min_mean_gap_deg_min']:
        return failed(f'2状態の平均|ROT|がほぼ同一です: {np.round(means, 3).tolist()} deg/min')
    probability = np.full((len(points), 2), np.nan)
    probability[order] = posterior
    keys = ['ship_name', 'route_id', 'run_id', 'point_index', 'source_row', 'timestamp']
    extras['state_probabilities'] = points[keys].assign(
        p_course_keeping=probability[:, keep_state], p_course_alteration=probability[:, 1 - keep_state]).iloc[np.sort(order)]
    labels[order] = np.array(names, dtype=object)[states]
    return labels, reasons, 'ok', '', extras


def classify(points, method, cfg):
    if method == 'rot_threshold':
        return classify_threshold(points, cfg, 'abs_rot_deg_min', 'rot_threshold_deg_min',
                                  'rot_threshold_end_deg_min', 'rot_unavailable')
    if method == 'curvature_threshold':
        return classify_threshold(points, cfg, 'abs_curvature_1_m', 'curvature_threshold_1_m',
                                  'curvature_threshold_end_1_m', 'curvature_unavailable')
    if method == 'hmm':
        return classify_hmm(points, cfg)
    raise ValueError(f'未対応の手法です: {method}')


def label_spans(points, labels):
    codes = pd.factorize(labels)[0]
    ids = make_runs_from_labels(points, codes)
    starts = np.r_[0, np.flatnonzero(np.diff(ids) != 0) + 1]
    ends = np.r_[starts[1:] - 1, len(ids) - 1]
    return [(int(a), int(b), labels[a]) for a, b in zip(starts, ends)]


def boundary_status(points, labels, edge, step):
    j = edge + step
    route, run = points['route_id'].to_numpy(), points['run_id'].to_numpy()
    if j < 0 or j >= len(points) or route[j] != route[edge]:
        return None, 'route_start' if step < 0 else 'route_end'
    if labels[j] == OUTSIDE:
        return None, 'cutoff'
    if labels[j] == UNKNOWN:
        return None, 'unknown'
    if run[j] != run[edge]:
        return None, 'data_gap'
    return j, ''


def net_change(points, labels, a, b, basis):
    heading = points['heading_used_deg'].to_numpy()
    if basis == 'outer':
        before, _ = boundary_status(points, labels, a, -1)
        after, _ = boundary_status(points, labels, b, 1)
        a, b = a if before is None else before, b if after is None else after
    return heading[b] - heading[a]


def postprocess(points, labels, cfg):
    labels = labels.copy()
    t = points['elapsed_s'].to_numpy()
    rot = points['rot_deg_min'].to_numpy()
    records = []

    def log(action, a, b, value, threshold):
        first, last = points.iloc[a], points.iloc[b]
        records.append({'ship_name': first['ship_name'], 'route_id': first['route_id'], 'run_id': first['run_id'],
                        'action': action, 'start_index': first['point_index'], 'end_index': last['point_index'],
                        'start_time': first['timestamp'], 'end_time': last['timestamp'],
                        'value': value, 'threshold': threshold})

    if cfg['merge_gap_s'] > 0:
        spans, i = label_spans(points, labels), 0
        while i + 2 < len(spans):
            (a, b, first), (c, d, middle), (e, f, last) = spans[i:i + 3]
            joined = points['route_id'].iloc[a] == points['route_id'].iloc[f] \
                and points['run_id'].iloc[a] == points['run_id'].iloc[f]
            same_side = np.sign(rot[a:b + 1].sum()) == np.sign(rot[e:f + 1].sum())
            if (first, middle, last) == (TURN, KEEP, TURN) and joined and same_side and t[e] - t[b] <= cfg['merge_gap_s']:
                labels[c:d + 1] = TURN
                log('merged_gap', c, d, t[e] - t[b], cfg['merge_gap_s'])
                spans[i:i + 3] = [(a, f, TURN)]
            else:
                i += 1

    spans = [(a, b) for a, b, label in label_spans(points, labels) if label == TURN]
    snapshot = labels.copy()
    for a, b in spans:
        checks = (('short_duration', t[b] - t[a], cfg['min_turn_duration_s']),
                  ('small_net_change', abs(net_change(points, snapshot, a, b, cfg['net_heading_change_basis'])),
                   cfg['min_net_heading_change_deg']))
        hit = next((c for c in checks if c[2] > 0 and c[1] < c[2]), None)
        if hit is None:
            continue
        censored = any(boundary_status(points, snapshot, e, s)[0] is None for e, s in ((a, -1), (b, 1)))
        log(('kept_censored_' if censored else 'removed_') + hit[0], a, b, hit[1], hit[2])
        if not censored:
            labels[a:b + 1] = KEEP
    columns = ['ship_name', 'route_id', 'run_id', 'action', 'start_index', 'end_index', 'start_time', 'end_time',
               'value', 'threshold']
    return labels, pd.DataFrame(records, columns=columns)


SEGMENT_COLUMNS = [
    'ship_name', 'route_id', 'run_id', 'segment_id', 'label', 'turn_number', 'start_index', 'end_index',
    'start_source_row', 'end_source_row', 'start_time', 'end_time', 'start_lat', 'start_lon', 'end_lat', 'end_lon',
    'start_x_berth_m', 'start_y_berth_m', 'end_x_berth_m', 'end_y_berth_m', 'n_points', 'duration_s', 'distance_m',
    'turn_direction', 'net_heading_change_deg', 'net_heading_change_outer_deg', 'total_abs_heading_change_deg',
    'direction_reversal', 'mean_abs_rot_deg_min', 'max_abs_rot_deg_min', 'mean_abs_curvature_1_m',
    'median_abs_curvature_1_m', 'max_abs_curvature_1_m', 'mean_speed_kt', 'wop_confirmed', 'wop_censor_reason',
    'pop_confirmed', 'pop_censor_reason', 'complete', 'single_point']

CANDIDATE_VALUES = ['run_id', 'point_index', 'source_row', 'timestamp', 'lat', 'lon', 'x_m', 'y_m', 'x_berth_m',
                    'y_berth_m', 'heading_deg', 'cog_deg', 'speed_kt', 'position_speed_kt', 'rot_deg_min',
                    'curvature_1_m', 'distance_to_berth_m', 'distance_L', 'position_reference']
CANDIDATE_COLUMNS = ['ship_name', 'route_id', 'segment_id', 'turn_number', 'candidate_type'] + CANDIDATE_VALUES + [
    'segment_complete', 'single_point', 'boundary_uncertain', 'adjacent_point_index', 'adjacent_source_row',
    'adjacent_time', 'adjacent_lat', 'adjacent_lon', 'boundary_interval_s']


def finite_stat(values, function):
    values = values[np.isfinite(values)]
    return float(function(values)) if len(values) else np.nan


def build_segments(points, labels, cfg):
    segment_ids = np.full(len(points), -1)
    records, candidates, turns = [], [], {}
    for a, b, label in label_spans(points, labels):
        if label not in (KEEP, TURN):
            continue
        g, sid = points.iloc[a:b + 1], len(records)
        segment_ids[a:b + 1] = sid
        first, last = g.iloc[0], g.iloc[-1]
        rot, curvature = g['rot_deg_min'].to_numpy(), g['abs_curvature_1_m'].to_numpy()
        heading = g['heading_used_deg'].to_numpy()
        turn = np.nan
        if label == TURN:
            turn = turns[first['route_id']] = turns.get(first['route_id'], 0) + 1
        ends = {'WOP': (a, -1), 'POP': (b, 1)}
        status = {k: boundary_status(points, labels, *v) for k, v in ends.items()} if label == TURN else {}
        complete = all(j is not None for j, _ in status.values()) if status else None
        net, outer = heading[-1] - heading[0], net_change(points, labels, a, b, 'outer')
        side = net if abs(net) > 1e-9 else np.nansum(rot)
        record = {
            'ship_name': first['ship_name'], 'route_id': first['route_id'], 'run_id': first['run_id'],
            'segment_id': sid, 'label': label, 'turn_number': turn,
            'start_index': first['point_index'], 'end_index': last['point_index'],
            'start_source_row': first['source_row'], 'end_source_row': last['source_row'],
            'start_time': first['timestamp'], 'end_time': last['timestamp'],
            **{f'{side_}_{c}': row[c] for side_, row in (('start', first), ('end', last))
               for c in ('lat', 'lon', 'x_berth_m', 'y_berth_m')},
            'n_points': len(g), 'duration_s': last['elapsed_s'] - first['elapsed_s'],
            'distance_m': np.hypot(np.diff(g['x_used_m']), np.diff(g['y_used_m'])).sum(),
            'turn_direction': ('right' if side > 0 else 'left' if side < 0 else 'none') if label == TURN else '',
            'net_heading_change_deg': net, 'net_heading_change_outer_deg': outer,
            'total_abs_heading_change_deg': np.abs(np.diff(heading)).sum(),
            'direction_reversal': bool(label == TURN and rot.min() <= -cfg['rot_threshold_deg_min']
                                       and rot.max() >= cfg['rot_threshold_deg_min']),
            'mean_abs_rot_deg_min': np.abs(rot).mean(), 'max_abs_rot_deg_min': np.abs(rot).max(),
            'mean_abs_curvature_1_m': finite_stat(curvature, np.mean),
            'median_abs_curvature_1_m': finite_stat(curvature, np.median),
            'max_abs_curvature_1_m': finite_stat(curvature, np.max), 'mean_speed_kt': g['speed_kt'].mean(),
            'complete': complete, 'single_point': len(g) == 1}
        for kind, (j, why) in status.items():
            record[f'{kind.lower()}_confirmed'], record[f'{kind.lower()}_censor_reason'] = j is not None, why
            if j is None:
                continue
            row, near = points.iloc[ends[kind][0]], points.iloc[j]
            candidates.append({
                'ship_name': row['ship_name'], 'route_id': row['route_id'], 'segment_id': sid, 'turn_number': turn,
                'candidate_type': f'{kind}_candidate', **{c: row[c] for c in CANDIDATE_VALUES},
                'segment_complete': complete, 'single_point': len(g) == 1, 'boundary_uncertain': len(g) == 1,
                'adjacent_point_index': near['point_index'], 'adjacent_source_row': near['source_row'],
                'adjacent_time': near['timestamp'], 'adjacent_lat': near['lat'], 'adjacent_lon': near['lon'],
                'boundary_interval_s': abs(row['elapsed_s'] - near['elapsed_s'])})
        records.append(record)
    segments = pd.DataFrame(records, columns=SEGMENT_COLUMNS)
    segments['turn_number'] = segments['turn_number'].astype('Int64')
    return segment_ids, segments, pd.DataFrame(candidates, columns=CANDIDATE_COLUMNS)


def run_method(points, method, cfg):
    raw, reasons, status, message, extras = classify(points, method, cfg)
    labels, log = postprocess(points, raw, cfg)
    segment_ids, segments, candidates = build_segments(points, labels, cfg)
    result = points.assign(unknown_reason=reasons, label_raw=raw, label=labels, segment_id=segment_ids)
    return MethodResult(method, result, segments, candidates, log, status, message, extras)


def summarize(result):
    label = result.points['label']
    turns = result.segments[result.segments['label'] == TURN]
    kinds = result.candidates['candidate_type']
    return {
        'method': result.method, 'status': result.status, 'message': result.message,
        'n_routes': result.points['route_id'].nunique(), 'n_turns': len(turns),
        'n_complete_turns': int((turns['complete'] == True).sum()),
        'n_incomplete_turns': int((turns['complete'] == False).sum()),
        'n_single_point_turns': int(turns['single_point'].sum()),
        'n_wop': int((kinds == 'WOP_candidate').sum()), 'n_pop': int((kinds == 'POP_candidate').sum()),
        'n_wop_censored': int((turns['wop_confirmed'] == False).sum()),
        'n_pop_censored': int((turns['pop_confirmed'] == False).sum()),
        'n_course_keeping_points': int((label == KEEP).sum()), 'n_course_alteration_points': int((label == TURN).sum()),
        'n_unknown_points': int((label == UNKNOWN).sum()), 'n_out_of_range_points': int((label == OUTSIDE).sum())}


def turn_overlaps(results):
    records = []
    for i, first in enumerate(results):
        for second in results[i + 1:]:
            left = first.segments[first.segments['label'] == TURN]
            right = second.segments[second.segments['label'] == TURN]
            for route_id in pd.unique(pd.concat([left['route_id'], right['route_id']])):
                A, B = left[left['route_id'] == route_id], right[right['route_id'] == route_id]
                matched = set()
                for _, p in A.iterrows():
                    hits = B[(B['start_time'] <= p['end_time']) & (B['end_time'] >= p['start_time'])]
                    matched.update(hits.index)
                    for q in [h for _, h in hits.iterrows()] or [None]:
                        records.append(overlap_record(route_id, first.method, second.method, p, q))
                for _, q in B.drop(index=list(matched)).iterrows():
                    records.append(overlap_record(route_id, first.method, second.method, None, q))
    return pd.DataFrame(records, columns=['route_id', 'method_a', 'method_b', 'turn_a', 'turn_b', 'overlap_s',
                                          'start_difference_s', 'end_difference_s'])


def overlap_record(route_id, method_a, method_b, p, q):
    record = {'route_id': route_id, 'method_a': method_a, 'method_b': method_b,
              'turn_a': None if p is None else p['turn_number'], 'turn_b': None if q is None else q['turn_number']}
    if p is not None and q is not None:
        overlap = min(p['end_time'], q['end_time']) - max(p['start_time'], q['start_time'])
        record.update(overlap_s=overlap.total_seconds(),
                      start_difference_s=(q['start_time'] - p['start_time']).total_seconds(),
                      end_difference_s=(q['end_time'] - p['end_time']).total_seconds())
    return record
