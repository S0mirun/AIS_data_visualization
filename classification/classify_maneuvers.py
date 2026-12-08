from pathlib import Path
import argparse
import itertools
import json
import math
import re
import sys
import warnings

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / 'DXT_custom'))
from config import CSV_DIR, OUT_DIR, ship_status

import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.collections import PolyCollection
from pyproj import CRS, Transformer
from sklearn.cluster import KMeans
from sklearn.preprocessing import StandardScaler
from sklearn.impute import SimpleImputer


CONFIG = {
    # 入力CSVのディレクトリ（1航跡 = 1ファイル、サブフォルダも検索）
    'input_dir': str(Path(CSV_DIR) / '_all'),
    'input_pattern': '*_beathing.csv',
    # 出力先（入力ディレクトリの外に設定）
    'output_dir': str(Path(OUT_DIR) / 'classification'),
    # 実行する手法: 'kmeans', 'hmm', 'cpd_kmeans'
    'methods': ['kmeans', 'hmm', 'cpd_kmeans'],
    # CSVのヘッダ: 'auto', True（あり）, False（なし）
    'csv_header': 'auto',
    'csv_encodings': ['utf-8-sig', 'cp932', 'utf-8'],
    # 船首方位として使用する列。GPS方位の定義がCOGならジャイロ方位に変更
    'heading_column': 'GPS方位',
    'heading_fallback': 'ジャイロ方位',
    # 速力として使用する列（単位はknotsを想定）。対水速力への置換は既定では行わない
    'speed_column': 'GPS船速',
    'speed_fallback': None,
    # 日時の書式。Noneなら自動判定
    'datetime_format': None,
    # 時間間隔がこの値を超えた箇所では別系列として処理 [秒]
    'max_gap_s': 180,
    # 最低速力・移動距離を下回る場合はCOG・斜航角・曲率を欠損とする
    'min_cog_speed_kt': 0.5,
    'min_cog_distance_m': 5.0,
    # 点単位の分類およびCPDに使用する特徴量
    # 候補: 'speed_kt', 'accel_kt_min', 'abs_rot_deg_min', 
    #       'abs_beta_deg', 'abs_curvature_1_m', 'abs_rot_accel_deg_min2'
    'point_features': ['speed_kt', 'accel_kt_min', 'abs_rot_deg_min'],
    # CPDで抽出した区間を分類する特徴量
    'segment_features': ['mean_speed_kt', 'speed_change_kt', 'abs_heading_change_deg',
                         'mean_abs_rot_deg_min', 'duration_s'],
    # 各手法のクラスタ数・HMM状態数（独立に変更可能）
    'n_clusters_kmeans': 8,
    'n_states_hmm': 8,
    'n_clusters_cpd': 5,
    'seed': 42,
    'kmeans_n_init': 20,
    # Gaussian HMMの学習設定
    'hmm_covariance': 'diag',
    'hmm_n_iter': 200,
    'hmm_restarts': 5,
    'hmm_tol': 1e-3,
    # PELTによる変化点検出の設定（penaltyが大きいほど分割が少ない）
    'cpd_model': 'rbf',
    'cpd_penalty': 1.0,
    'cpd_min_size': 3,
    'cpd_jump': 1,
    # 船型描画の寸法 [m]。GPS位置は船体中心と仮定
    'ship_length_m': ship_status.Lpp,
    'ship_beam_m': ship_status.B,
    # 重ね書きの基準: 'heading'（初期船首方位）または 'cog'（初期進行方位）
    'align_by': 'heading',
    # Trueなら左回頭区間を左右反転して右回頭に統一（既定では実形状を保持）
    'mirror_left_turns': False,
    # 可視化の対象とする最低点数（分類結果のCSVからは除外しない）
    'min_plot_points': 2,
    # 船型を描く間隔 [サンプル数]
    'ship_stride': 1,
    # クラスごとの最大描画区間数。Noneなら全区間
    'max_overlay_segments': None,
    'ship_alpha': 0.08,
    'track_alpha': 0.18,
    # クラス間で同じ表示範囲にするか
    'shared_overlay_limits': False,
    # 航跡全体の色分け図を各CSVについて保存するか
    'save_route_plots': True,
    # 各クラスの代表・平均軌跡を保存するか（平均は相対時間で補間）
    'save_representatives': True,
    'mean_samples': 101,
    'berth_speed_kt': 0.5,
    'berth_heading_column': 'ジャイロ方位',
    'ellipse_n_std': 2.0,
    'dist_show_points': True,
    'dist_point_alpha': 0.15,
    'dist_turn_column': 'total_abs_heading_change_deg',
    'dist_radius_column': 'median_radius_m',
    'dpi': 180,
}

COLUMNS = ['日付', '時刻', '緯度', '経度', 'GPS方位', 'ジャイロ方位',
           'GPS船速', 'ログ船速', '風向', '風速']


def angle_diff(x):
    return (np.asarray(x) + 180.0) % 360.0 - 180.0


def parse_coord(value, latitude):
    s = str(value).strip().upper().replace('−', '-').replace('．', '.')
    if not s or s in {'NAN', 'NONE', 'NA', '--'}:
        return np.nan
    hemi = re.search(r'[NSEW]\s*$', s)
    h = hemi.group().strip() if hemi else None
    if h and h not in ('NS' if latitude else 'EW'):
        return np.nan
    if hemi:
        s = s[:hemi.start()].strip()
    try:
        if '°' in s or 'º' in s or '度' in s:
            parts = re.findall(r'[-+]?\d+(?:\.\d+)?', s)
            if len(parts) not in (2, 3):
                return np.nan
            deg, minute = map(float, parts[:2])
            sec = float(parts[2]) if len(parts) == 3 else 0.0
            if not (0 <= minute < 60 and 0 <= sec < 60):
                return np.nan
            v = math.copysign(abs(deg) + minute / 60 + sec / 3600, deg)
        else:
            v = float(s)
        if h:
            v = abs(v) * (-1 if h in 'SW' else 1)
        return v if abs(v) <= (90 if latitude else 180) else np.nan
    except (ValueError, OverflowError):
        return np.nan


def read_csv(path, cfg):
    for encoding in cfg['csv_encodings']:
        try:
            raw = pd.read_csv(path, encoding=encoding, header=None, dtype=str,
                              skip_blank_lines=True)
            break
        except UnicodeDecodeError:
            continue
    else:
        raise ValueError('CSV encoding could not be detected')
    if raw.empty:
        raise ValueError('Empty CSV')
    first = [str(x).strip().lstrip('\ufeff') for x in raw.iloc[0]]
    header = cfg['csv_header']
    if header == 'auto':
        header = {'日付', '時刻', '緯度', '経度'}.issubset(first)
    if header:
        raw = raw.iloc[1:].copy()
        raw.columns = first
    else:
        if raw.shape[1] != len(COLUMNS):
            raise ValueError(f'Expected {len(COLUMNS)} columns, got {raw.shape[1]}')
        raw.columns = COLUMNS
    if not set(COLUMNS).issubset(raw.columns):
        raise ValueError(f'Missing columns: {set(COLUMNS) - set(raw.columns)}')
    raw = raw[COLUMNS].copy()
    raw.insert(0, 'source_row', raw.index.to_numpy() + 1)
    return raw.reset_index(drop=True)


def numeric(s):
    return pd.to_numeric(s.astype(str).str.strip().str.replace('−', '-', regex=False),
                         errors='coerce').replace([np.inf, -np.inf], np.nan)


def select_sensor(df, primary, fallback, is_heading):
    a = numeric(df[primary])
    a = a.where(a.between(0, 360, inclusive='left') if is_heading else a.ge(0))
    src = pd.Series(primary, index=df.index).where(a.notna())
    if fallback and fallback != primary:
        b = numeric(df[fallback])
        b = b.where(b.between(0, 360, inclusive='left') if is_heading else b.ge(0))
        src = src.mask(a.isna() & b.notna(), fallback)
        a = a.fillna(b)
    return a, src


def derivative(v, t):
    if len(v) < 2:
        return np.full(len(v), np.nan)
    return np.gradient(v, t)


def berth_frame(df, cfg):
    slow = df['speed_kt'].to_numpy() < cfg['berth_speed_kt']
    fast = np.flatnonzero(~slow)
    n_tail = max(len(df) - (fast[-1] + 1 if len(fast) else 0), 1)
    tail = df.iloc[len(df) - n_tail:]
    bx, by = tail['x_m'].mean(), tail['y_m'].mean()
    col = cfg['berth_heading_column']
    hb = numeric(tail[col]) if col and col in tail else pd.Series(dtype=float)
    hb = hb.where(hb.between(0, 360, inclusive='left')).dropna()
    if hb.empty:
        hb = tail['heading_deg']
    r = np.deg2rad(hb.to_numpy(dtype=float))
    psi = float(np.rad2deg(np.arctan2(np.sin(r).mean(), np.cos(r).mean())) % 360)
    th = np.deg2rad(psi)
    dx, dy = df['x_m'] - bx, df['y_m'] - by
    info = {'berth_lat': tail['lat'].mean(), 'berth_lon': tail['lon'].mean(),
            'berth_heading_deg': psi, 'berth_tail_points': n_tail}
    return dx*np.cos(th) - dy*np.sin(th), dx*np.sin(th) + dy*np.cos(th), info


def preprocess(path, route_id, cfg):
    df = read_csv(path, cfg)
    df['timestamp'] = pd.to_datetime(df['日付'].str.strip() + ' ' + df['時刻'].str.strip(),
                                     format=cfg['datetime_format'], errors='coerce')
    df['lat'] = df['緯度'].map(lambda x: parse_coord(x, True))
    df['lon'] = df['経度'].map(lambda x: parse_coord(x, False))
    df['heading_deg'], df['heading_source'] = select_sensor(df, cfg['heading_column'], cfg['heading_fallback'], True)
    df['speed_kt'], df['speed_source'] = select_sensor(df, cfg['speed_column'], cfg['speed_fallback'], False)
    n_raw = len(df)
    df = df.dropna(subset=['timestamp']).sort_values('timestamp', kind='stable')
    df = df.drop_duplicates('timestamp', keep='first').reset_index(drop=True)
    valid = df[['lat', 'lon', 'heading_deg', 'speed_kt']].notna().all(axis=1)
    gap = df['timestamp'].diff().dt.total_seconds().gt(cfg['max_gap_s'])
    sensor_change = df['heading_source'].ne(df['heading_source'].shift()) | df['speed_source'].ne(df['speed_source'].shift())
    df['run_id'] = (gap | ~valid | ~valid.shift(fill_value=False) | sensor_change).cumsum()
    df = df.loc[valid].copy()
    sizes = df.groupby('run_id')['run_id'].transform('size')
    df = df.loc[sizes >= 2].reset_index(drop=True)
    if df.empty:
        raise ValueError('No valid contiguous run of at least two samples')
    lat0, lon0 = df['lat'].iloc[0], df['lon'].iloc[0]
    local_crs = CRS.from_proj4(f'+proj=aeqd +lat_0={lat0} +lon_0={lon0} +datum=WGS84 +units=m +no_defs')
    transformer = Transformer.from_crs('EPSG:4326', local_crs, always_xy=True)
    df['x_m'], df['y_m'] = transformer.transform(df['lon'].to_numpy(), df['lat'].to_numpy())
    df['x_berth_m'], df['y_berth_m'], berth = berth_frame(df, cfg)
    df['route_id'] = route_id
    df['point_index'] = np.arange(len(df))
    for _, g in df.groupby('run_id', sort=False):
        ix = g.index
        t = (g['timestamp'] - g['timestamp'].iloc[0]).dt.total_seconds().to_numpy()
        x, y = g['x_m'].to_numpy(), g['y_m'].to_numpy()
        u = g['speed_kt'].to_numpy()
        h = np.rad2deg(np.unwrap(np.deg2rad(g['heading_deg'].to_numpy())))
        vx, vy = derivative(x, t), derivative(y, t)
        pos_speed = np.hypot(vx, vy)
        step = np.r_[np.nan, np.hypot(np.diff(x), np.diff(y))]
        dt = np.r_[np.nan, np.diff(t)]
        local_dt = np.gradient(t)
        cog = np.degrees(np.arctan2(vx, vy)) % 360
        cog_ok = (u >= cfg['min_cog_speed_kt']) & (pos_speed / 0.514444 >= cfg['min_cog_speed_kt']) & (pos_speed * local_dt >= cfg['min_cog_distance_m'])
        cog[~cog_ok] = np.nan
        beta = angle_diff(h - cog)
        r = derivative(h, t) * 60
        ax, ay = derivative(vx, t), derivative(vy, t)
        kappa = np.full(len(g), np.nan)
        if len(g) >= 3:
            np.divide(vy * ax - vx * ay, pos_speed**3, out=kappa, where=cog_ok & (pos_speed > 0))
        radius = np.full(len(g), np.nan)
        np.divide(1., np.abs(kappa), out=radius, where=np.abs(kappa) > 1e-9)
        values = {'dt_s': dt, 'heading_unwrapped_deg': h, 'cog_deg': cog,
                  'beta_deg': beta, 'abs_beta_deg': np.abs(beta), 'rot_deg_min': r,
                  'abs_rot_deg_min': np.abs(r), 'accel_kt_min': derivative(u, t)*60,
                  'rot_accel_deg_min2': derivative(r, t)*60, 'curvature_1_m': kappa,
                  'abs_curvature_1_m': np.abs(kappa), 'radius_m': radius,
                  'step_distance_m': step, 'position_speed_kt': pos_speed / 0.514444}
        values['abs_rot_accel_deg_min2'] = np.abs(values['rot_accel_deg_min2'])
        for name, v in values.items():
            df.loc[ix, name] = v
    return df, {'route_id': route_id, 'source_file': str(path), 'raw_rows': n_raw,
                'valid_rows': len(df), 'excluded_rows': n_raw-len(df), 'runs': df['run_id'].nunique(), **berth}


def fit_scale(frame, columns):
    a = frame[columns].replace([np.inf, -np.inf], np.nan).astype(float)
    missing = a.isna().sum()
    if a.isna().all().any():
        raise ValueError(f'All-missing feature(s): {list(a.columns[a.isna().all()])}')
    imputer = SimpleImputer(strategy='median')
    scaler = StandardScaler()
    z = scaler.fit_transform(imputer.fit_transform(a))
    info = pd.DataFrame({'feature': columns, 'impute_median': imputer.statistics_,
                         'mean': scaler.mean_, 'scale': scaler.scale_, 'missing_count': missing.to_numpy()})
    return z, info


def fit_kmeans(z, k, cfg):
    if len(z) < k or len(np.unique(z, axis=0)) < k:
        raise ValueError(f'Need at least {k} distinct samples; got {len(np.unique(z, axis=0))}')
    model = KMeans(n_clusters=k, n_init=cfg['kmeans_n_init'], random_state=cfg['seed'])
    return model.fit_predict(z), model


def fit_hmm(z, lengths, cfg):
    from hmmlearn.hmm import GaussianHMM
    k = cfg['n_states_hmm']
    if len(z) < k or len(np.unique(z, axis=0)) < k:
        raise ValueError(f'Need at least {k} distinct samples for HMM')
    best = None
    scores = []
    for i in range(cfg['hmm_restarts']):
        model = GaussianHMM(n_components=k, covariance_type=cfg['hmm_covariance'],
                            n_iter=cfg['hmm_n_iter'], tol=cfg['hmm_tol'],
                            min_covar=1e-3, random_state=cfg['seed']+i)
        try:
            model.fit(z, lengths)
            score = float(model.score(z, lengths))
            scores.append({'seed': cfg['seed']+i, 'log_likelihood': score,
                           'converged': bool(model.monitor_.converged), 'iterations': int(model.monitor_.iter)})
            if np.isfinite(score) and (best is None or score > best[0]):
                best = (score, model)
        except (ValueError, FloatingPointError, np.linalg.LinAlgError) as exc:
            scores.append({'seed': cfg['seed']+i, 'error': str(exc)})
    if best is None:
        raise RuntimeError(f'All HMM restarts failed: {scores}')
    model = best[1]
    return model.predict(z, lengths), model, pd.DataFrame(scores)


def runs(points):
    return points.groupby(['route_id', 'run_id'], sort=False)


def make_runs_from_labels(points, labels):
    segment_ids = np.empty(len(points), dtype=int)
    counter = 0
    for _, g in runs(points):
        ix = g.index.to_numpy()
        boundaries = np.r_[0, np.flatnonzero(np.diff(labels[ix]) != 0)+1, len(ix)]
        for a, b in zip(boundaries[:-1], boundaries[1:]):
            segment_ids[ix[a:b]] = counter
            counter += 1
    return segment_ids


def cpd_segments(points, z, cfg):
    import ruptures as rpt
    segment_ids = np.empty(len(points), dtype=int)
    counter = 0
    for _, g in runs(points):
        ix = g.index.to_numpy()
        if len(ix) < 2*cfg['cpd_min_size']:
            ends = [len(ix)]
        else:
            ends = rpt.Pelt(model=cfg['cpd_model'], min_size=cfg['cpd_min_size'],
                            jump=cfg['cpd_jump']).fit(z[ix]).predict(pen=cfg['cpd_penalty'])
        start = 0
        for end in ends:
            segment_ids[ix[start:end]] = counter
            counter += 1
            start = end
    return segment_ids


def segment_summary(points, segment_ids):
    work = points.assign(segment_id=segment_ids)
    records = []
    for sid, g in work.groupby('segment_id', sort=True):
        x, y = g['x_m'].to_numpy(), g['y_m'].to_numpy()
        h, u = g['heading_unwrapped_deg'].to_numpy(), g['speed_kt'].to_numpy()
        dh = h[-1]-h[0]
        duration = (g['timestamp'].iloc[-1]-g['timestamp'].iloc[0]).total_seconds()
        distance = np.hypot(np.diff(x), np.diff(y)).sum()
        records.append({'segment_id': sid, 'route_id': g['route_id'].iloc[0],
                        'run_id': g['run_id'].iloc[0], 'start_index': g['point_index'].iloc[0],
                        'end_index': g['point_index'].iloc[-1], 'start_source_row': g['source_row'].iloc[0],
                        'end_source_row': g['source_row'].iloc[-1], 'start_time': g['timestamp'].iloc[0],
                        'end_time': g['timestamp'].iloc[-1], 'n_points': len(g), 'duration_s': duration,
                        'mean_speed_kt': u.mean(), 'entry_speed_kt': u[0], 'exit_speed_kt': u[-1],
                        'min_speed_kt': u.min(), 'speed_change_kt': u[-1]-u[0],
                        'speed_reduction_ratio': (u[0]-u[-1])/u[0] if u[0] > 0 else np.nan,
                        'heading_change_deg': dh, 'abs_heading_change_deg': abs(dh),
                        'total_abs_heading_change_deg': np.abs(np.diff(h)).sum(),
                        'mean_rot_deg_min': g['rot_deg_min'].mean(),
                        'mean_abs_rot_deg_min': g['abs_rot_deg_min'].mean(),
                        'max_abs_rot_deg_min': g['abs_rot_deg_min'].max(),
                        'mean_abs_beta_deg': g['abs_beta_deg'].mean(),
                        'mean_abs_curvature_1_m': g['abs_curvature_1_m'].mean(),
                        'median_radius_m': g['radius_m'].median() if g['radius_m'].notna().any() else np.nan,
                        'distance_m': distance, 'displacement_m': np.hypot(x[-1]-x[0], y[-1]-y[0])})
    return pd.DataFrame(records)


def aligned_segment(g, cfg):
    x = g['x_m'].to_numpy() - g['x_m'].iloc[0]
    y = g['y_m'].to_numpy() - g['y_m'].iloc[0]
    heading = g['heading_unwrapped_deg'].to_numpy()
    initial = heading[0]
    if cfg['align_by'] == 'cog' and np.isfinite(g['cog_deg'].iloc[0]):
        initial = g['cog_deg'].iloc[0]
    theta = np.deg2rad(90-initial)
    pos = np.column_stack((x*np.cos(theta)+y*np.sin(theta), -x*np.sin(theta)+y*np.cos(theta)))
    psi = np.deg2rad(initial-heading)
    if cfg['mirror_left_turns'] and heading[-1]-heading[0] < 0:
        pos[:, 1] *= -1
        psi *= -1
    t = (g['timestamp']-g['timestamp'].iloc[0]).dt.total_seconds().to_numpy()
    return pos, psi, t


def hull_vertices(pos, psi, cfg):
    L, B = cfg['ship_length_m'], cfg['ship_beam_m']
    hull = np.array([[-.5*L,-.5*B],[.30*L,-.5*B],[.5*L,0],
                     [.30*L,.5*B],[-.5*L,.5*B]])
    c, s = np.cos(psi), np.sin(psi)
    return np.stack((pos[:,0,None]+c[:,None]*hull[:,0]-s[:,None]*hull[:,1],
                     pos[:,1,None]+s[:,None]*hull[:,0]+c[:,None]*hull[:,1]), axis=-1)


def class_color(k):
    return plt.get_cmap('tab20')(int(k) % 20)


def style_axes(ax, title):
    ax.set(title=title, xlabel='x [m]', ylabel='y [m]')
    ax.set_aspect('equal', adjustable='box')
    ax.grid(alpha=.2)


def save_fig(fig, path, cfg):
    fig.savefig(path, dpi=cfg['dpi'], bbox_inches='tight')
    plt.close(fig)


def save_route_plots(points, out, cfg):
    folder = out / 'routes'
    folder.mkdir(exist_ok=True)
    feats = cfg['point_features']
    for route_id, g in points.groupby('route_id', sort=False):
        g = g.reset_index(drop=True)
        fig = plt.figure(figsize=(17, 8), layout='constrained')
        gs = fig.add_gridspec(len(feats), 2, width_ratios=[1, 1.15])
        ax = fig.add_subplot(gs[:, 0])
        for _, run in g.groupby('run_id', sort=False):
            ax.plot(run['x_berth_m'], run['y_berth_m'], color='0.7', lw=.8, zorder=1)
        for cl, group in g.groupby('class_id'):
            ax.scatter(group['x_berth_m'], group['y_berth_m'], s=12, color=class_color(cl), label=f'Class {cl}', zorder=2)
        for _, seg in g.groupby('segment_id', sort=False):
            ax.plot(seg['x_berth_m'], seg['y_berth_m'], color=class_color(seg['class_id'].iloc[0]), lw=1.3)
        ax.add_collection(PolyCollection(hull_vertices(np.zeros((1, 2)), np.array([np.pi/2]), cfg),
                                         facecolors='none', edgecolors='black', linewidths=1, zorder=3))
        ax.scatter(g['x_berth_m'].iloc[0], g['y_berth_m'].iloc[0], marker='o', facecolors='none', edgecolors='black', s=70, label='Start')
        ax.scatter(0, 0, marker='x', color='black', s=50, label='Berth', zorder=4)
        ax.autoscale_view()
        style_axes(ax, route_id)
        ax.set(xlabel='x (berth frame) [m]', ylabel='y (berth frame) [m]')
        ax.legend(loc='best', fontsize=8)
        t = (g['timestamp'] - g['timestamp'].iloc[0]).dt.total_seconds().to_numpy() / 60
        t_next = np.r_[t[1:], t[-1]]
        seg_ids, cls = g['segment_id'].to_numpy(), g['class_id'].to_numpy()
        starts = np.r_[0, np.flatnonzero(np.diff(seg_ids) != 0) + 1]
        ends = np.r_[starts[1:] - 1, len(g) - 1]
        first = None
        for k, f in enumerate(feats):
            tax = fig.add_subplot(gs[k, 1], sharex=first)
            first = first or tax
            for a, b in zip(starts, ends):
                tax.axvspan(t[a], t_next[b], color=class_color(cls[a]), alpha=.3, lw=0)
                tax.axvline(t[a], color='0.3', lw=.4, alpha=.6)
            for _, run in g.groupby('run_id', sort=False):
                tax.plot(t[run.index], run[f], color='black', lw=.8, marker='.', ms=2.5)
            tax.set_ylabel(f)
            tax.grid(alpha=.2)
            if k < len(feats) - 1:
                tax.tick_params(labelbottom=False)
            else:
                tax.set_xlabel('Time [min]')
        save_fig(fig, folder / f'{route_id}.png', cfg)


def draw_class_distribution(ax, data, xcol, ycol, cfg, logx=False, logy=False):
    t = np.linspace(0, 2*np.pi, 200)
    back = lambda v: np.column_stack([10**v[:, 0] if logx else v[:, 0], 10**v[:, 1] if logy else v[:, 1]])
    for cl, g in data.groupby('class_id'):
        v = g[[xcol, ycol]].astype(float).replace([np.inf, -np.inf], np.nan).dropna().to_numpy()
        if logx:
            v = v[v[:, 0] > 0]; v[:, 0] = np.log10(v[:, 0])
        if logy:
            v = v[v[:, 1] > 0]; v[:, 1] = np.log10(v[:, 1])
        if len(v) == 0:
            continue
        color = class_color(cl)
        if cfg['dist_show_points']:
            pv = back(v)
            ax.scatter(pv[:, 0], pv[:, 1], s=4, color=color, alpha=cfg['dist_point_alpha'], lw=0, rasterized=True)
        m = v.mean(axis=0)
        if len(v) >= 3:
            w, U = np.linalg.eigh(np.cov(v.T))
            e = m + (U @ (cfg['ellipse_n_std'] * np.sqrt(np.clip(w, 0, None))[:, None] * np.vstack((np.cos(t), np.sin(t))))).T
            pe = back(e)
            ax.plot(pe[:, 0], pe[:, 1], color=color, lw=1.6)
        pm = back(m[None, :])
        ax.scatter(pm[:, 0], pm[:, 1], marker='X', s=90, color=color, edgecolors='black', lw=.8, zorder=5,
                   label=f'Class {cl} (n={len(v)})')
    if logx:
        ax.set_xscale('log')
    if logy:
        ax.set_yscale('log')
    ax.set(xlabel=xcol, ylabel=ycol)
    ax.grid(alpha=.2, which='both')


def plot_distributions(p, s, out, cfg, segment_level):
    folder = out / 'distribution'
    folder.mkdir(exist_ok=True)
    data, feats = (s, cfg['segment_features']) if segment_level else (p, cfg['point_features'])
    pairs = list(itertools.combinations(feats, 2))
    if pairs:
        nc = min(3, len(pairs)); nr = math.ceil(len(pairs)/nc)
        fig, axes = plt.subplots(nr, nc, figsize=(5*nc, 4.5*nr), squeeze=False, layout='constrained')
        for ax, (a, b) in zip(axes.flat, pairs):
            draw_class_distribution(ax, data, a, b, cfg)
        for ax in list(axes.flat)[len(pairs):]:
            ax.set_visible(False)
        axes.flat[0].legend(fontsize=7)
        fig.suptitle(f"{'Segment' if segment_level else 'Point'} features | mean (X) and {cfg['ellipse_n_std']:g}σ covariance ellipse")
        save_fig(fig, folder / 'feature_pairs.png', cfg)
    fig, ax = plt.subplots(figsize=(7, 6), layout='constrained')
    draw_class_distribution(ax, s, cfg['dist_turn_column'], cfg['dist_radius_column'], cfg, logy=True)
    ax.set(xlabel=f"{cfg['dist_turn_column']} [deg]", ylabel=f"{cfg['dist_radius_column']} [m]",
           title=f"Segments | mean (X) and {cfg['ellipse_n_std']:g}σ covariance ellipse")
    ax.legend(fontsize=7)
    save_fig(fig, folder / 'heading_vs_radius.png', cfg)


def collect_aligned(points, cfg):
    result = {}
    for sid, g in points.groupby('segment_id', sort=False):
        if len(g) < max(2, cfg['min_plot_points']):
            continue
        cl = int(g['class_id'].iloc[0])
        pos, psi, t = aligned_segment(g, cfg)
        result.setdefault(cl, []).append((int(sid), pos, psi, t))
    return result


def sample_items(items, cfg, cl):
    limit = cfg['max_overlay_segments']
    if limit is None or len(items) <= limit:
        return items
    rng = np.random.default_rng(cfg['seed'] + cl)
    return [items[i] for i in sorted(rng.choice(len(items), size=limit, replace=False))]


def overlay_limits(groups, cfg):
    chunks = [p for items in groups.values() for _, p, _, _ in items]
    if not chunks:
        return None
    lo = np.min([p.min(axis=0) for p in chunks], axis=0)
    hi = np.max([p.max(axis=0) for p in chunks], axis=0)
    pad = cfg['ship_length_m']*.65
    return (lo[0]-pad, hi[0]+pad, lo[1]-pad, hi[1]+pad)


def draw_overlay(ax, items, cl, cfg, total, limits):
    color = class_color(cl)
    polygons = []
    for _, pos, psi, _ in items:
        ax.plot(pos[:,0], pos[:,1], color=color, lw=.65, alpha=cfg['track_alpha'])
        ix = np.unique(np.r_[np.arange(0,len(pos),cfg['ship_stride']),len(pos)-1])
        polygons.extend(hull_vertices(pos[ix], psi[ix], cfg))
    if polygons:
        ax.add_collection(PolyCollection(polygons, facecolors=[color], edgecolors=[color],
                                        linewidths=.45, alpha=cfg['ship_alpha']))
    ax.scatter(0,0,s=18,c='black',zorder=4)
    ax.autoscale_view()
    if limits:
        ax.set_xlim(*limits[:2]); ax.set_ylim(*limits[2:])
    style_axes(ax, f'Class {cl} | {len(items)}/{total} segments')


def plot_overlays(points, out, cfg):
    all_groups = collect_aligned(points, cfg)
    classes = sorted(points['class_id'].unique())
    chosen = {cl: sample_items(all_groups.get(cl, []), cfg, cl) for cl in classes}
    limits = overlay_limits(chosen, cfg) if cfg['shared_overlay_limits'] else None
    folder = out / 'overlays'
    folder.mkdir(exist_ok=True)
    nc = min(3,len(classes)); nr = math.ceil(len(classes)/nc)
    fig, axes = plt.subplots(nr,nc,figsize=(5*nc,4.7*nr),squeeze=False,layout='constrained')
    for ax, cl in zip(axes.flat, classes):
        items = chosen[cl]
        draw_overlay(ax, items, cl, cfg, len(all_groups.get(cl, [])), limits)
        single, sax = plt.subplots(figsize=(8,7),layout='constrained')
        draw_overlay(sax, items, cl, cfg, len(all_groups.get(cl, [])), limits)
        save_fig(single, folder / f'class_{cl:02d}.png', cfg)
    for ax in list(axes.flat)[len(classes):]:
        ax.set_visible(False)
    save_fig(fig, out / 'all_class_overlays.png', cfg)
    if cfg['save_representatives']:
        plot_representatives(all_groups, classes, out, cfg)


def plot_representatives(groups, classes, out, cfg):
    q = np.linspace(0,1,cfg['mean_samples'])
    nc = min(3,len(classes)); nr = math.ceil(len(classes)/nc)
    fig, axes = plt.subplots(nr,nc,figsize=(5*nc,4.7*nr),squeeze=False,layout='constrained')
    records = []
    for ax, cl in zip(axes.flat, classes):
        items = groups.get(cl, [])
        if not items:
            style_axes(ax, f'Class {cl} | no eligible segments')
            continue
        arr = np.array([np.column_stack([np.interp(q,t/t[-1],p[:,j]) for j in range(2)])
                        for _,p,_,t in items])
        mean = arr.mean(axis=0)
        ix = int(np.argmin(np.mean(np.sum((arr-mean)**2,axis=2),axis=1)))
        sid, pos, psi, _ = items[ix]
        ax.plot(mean[:,0],mean[:,1],color='black',lw=2,ls='--',label='Mean (relative time)')
        ax.plot(pos[:,0],pos[:,1],color=class_color(cl),lw=1.5,label=f'Representative #{sid}')
        ii = np.unique(np.r_[np.arange(0,len(pos),cfg['ship_stride']),len(pos)-1])
        ax.add_collection(PolyCollection(hull_vertices(pos[ii],psi[ii],cfg),facecolors=[class_color(cl)],
                                        edgecolors=[class_color(cl)],alpha=.20,linewidths=.6))
        ax.autoscale_view(); ax.legend(fontsize=8)
        style_axes(ax,f'Class {cl} | n={len(items)}')
        for phase, m in zip(q,mean):
            records.append({'class_id':cl,'relative_time':phase,'mean_x_m':m[0],'mean_y_m':m[1],
                            'representative_segment_id':sid,'n_segments':len(items)})
    for ax in list(axes.flat)[len(classes):]:
        ax.set_visible(False)
    save_fig(fig,out/'representative_mean_tracks.png',cfg)
    pd.DataFrame(records,columns=['class_id','relative_time','mean_x_m','mean_y_m','representative_segment_id','n_segments']).to_csv(out/'mean_tracks.csv',index=False,encoding='utf-8-sig')


def csv_save(df, path):
    df.to_csv(path,index=False,encoding='utf-8-sig')


def export_method(points, segment_ids, labels, out, cfg, summaries=None):
    out.mkdir(parents=True,exist_ok=True)
    p = points.assign(class_id=labels,segment_id=segment_ids)
    s = segment_summary(points,segment_ids) if summaries is None else summaries.copy()
    mapping = p.groupby('segment_id')['class_id'].first()
    s['class_id'] = s['segment_id'].map(mapping)
    csv_save(p,out/'classified_points.csv')
    csv_save(s,out/'classified_segments.csv')
    counts = s.groupby('class_id').agg(n_segments=('segment_id','size'),n_points=('n_points','sum'),
                                     n_routes=('route_id','nunique'),mean_duration_s=('duration_s','mean'))
    means = s.groupby('class_id')[['mean_speed_kt','speed_change_kt','abs_heading_change_deg','mean_abs_rot_deg_min',
                                   'mean_abs_beta_deg','median_radius_m','distance_m']].mean()
    csv_save(counts.join(means).reset_index(),out/'class_summary.csv')
    point_means = p.groupby('class_id')[cfg['point_features']].mean().reset_index()
    csv_save(point_means,out/'point_class_means.csv')
    if cfg['save_route_plots']:
        save_route_plots(p,out,cfg)
    plot_overlays(p,out,cfg)
    plot_distributions(p,s,out,cfg,summaries is not None)
    return p,s


def execute(cfg):
    source = Path(cfg['input_dir']).expanduser().resolve()
    out = Path(cfg['output_dir']).expanduser().resolve()
    if not source.is_dir():
        raise FileNotFoundError(source)
    if out == source or source in out.parents:
        raise ValueError('Set output_dir outside input_dir')
    paths = sorted(p for p in source.rglob(cfg['input_pattern']) if p.is_file())
    if not paths:
        raise ValueError(f'No CSV files matching {cfg["input_pattern"]} in {source}')
    if cfg['ship_stride'] < 1 or cfg['mean_samples'] < 2 or cfg['cpd_min_size'] < 2:
        raise ValueError('Invalid configuration: ship_stride, mean_samples or cpd_min_size')
    if cfg['align_by'] not in ('heading','cog'):
        raise ValueError('align_by must be heading or cog')
    if cfg['max_overlay_segments'] is not None and cfg['max_overlay_segments'] < 1:
        raise ValueError('max_overlay_segments must be positive or None')
    if not cfg['methods'] or set(cfg['methods'])-{'kmeans','hmm','cpd_kmeans'}:
        raise ValueError('Unknown or empty methods')
    if 'hmm' in cfg['methods']:
        import hmmlearn
    if 'cpd_kmeans' in cfg['methods']:
        import ruptures
    out.mkdir(parents=True,exist_ok=True)
    (out/'config.json').write_text(json.dumps(cfg,ensure_ascii=False,indent=2),encoding='utf-8')
    frames, report = [], []
    for i,path in enumerate(paths):
        rid = f'{i:05d}_{re.sub(r"[^\w.-]","_",path.stem)}'
        try:
            p,info = preprocess(path,rid,cfg)
            frames.append(p); report.append({**info,'status':'ok'})
            print(f'{rid}: {len(p)} points')
        except (ValueError, OSError, pd.errors.ParserError) as exc:
            report.append({'route_id':rid,'source_file':str(path),'status':'skipped','error':str(exc)})
            warnings.warn(f'{path}: {exc}')
    csv_save(pd.DataFrame(report),out/'input_report.csv')
    if not frames:
        raise ValueError('No usable input files; see input_report.csv')
    points = pd.concat(frames,ignore_index=True)
    csv_save(points,out/'preprocessed_points.csv')
    z,scaling = fit_scale(points,cfg['point_features'])
    csv_save(scaling,out/'point_feature_scaling.csv')
    lengths = [len(g) for _,g in runs(points)]
    for method in cfg['methods']:
        print(f'Running {method} ...')
        n = {'kmeans': cfg['n_clusters_kmeans'], 'hmm': cfg['n_states_hmm'], 'cpd_kmeans': cfg['n_clusters_cpd']}[method]
        dest = out/f'{method}_{n}'
        dest.mkdir(exist_ok=True)
        if method=='kmeans':
            labels,model = fit_kmeans(z,cfg['n_clusters_kmeans'],cfg)
            ids = make_runs_from_labels(points,labels)
            export_method(points,ids,labels,dest,cfg)
            csv_save(pd.DataFrame(model.cluster_centers_,columns=cfg['point_features']).rename_axis('class_id').reset_index(),dest/'cluster_centers_scaled.csv')
        elif method=='hmm':
            labels,model,score = fit_hmm(z,lengths,cfg)
            ids = make_runs_from_labels(points,labels)
            export_method(points,ids,labels,dest,cfg)
            csv_save(score,dest/'training_scores.csv')
            states = np.arange(model.n_components)
            csv_save(pd.DataFrame(model.transmat_,index=states,columns=[f'to_{i}' for i in states]).rename_axis('from_state').reset_index(),dest/'transition_matrix.csv')
            csv_save(pd.DataFrame(model.means_,columns=cfg['point_features']).rename_axis('class_id').reset_index(),dest/'state_means_scaled.csv')
            csv_save(pd.DataFrame({'class_id':states,'initial_probability':model.startprob_}),dest/'initial_probabilities.csv')
            posterior = pd.DataFrame(model.predict_proba(z,lengths),columns=[f'state_{i}' for i in states])
            csv_save(pd.concat([points[['route_id','point_index','timestamp']],posterior],axis=1),dest/'state_probabilities.csv')
        else:
            ids = cpd_segments(points,z,cfg)
            summaries = segment_summary(points,ids)
            zz,info = fit_scale(summaries,cfg['segment_features'])
            cl,model = fit_kmeans(zz,cfg['n_clusters_cpd'],cfg)
            label_map = dict(zip(summaries['segment_id'],cl))
            labels = np.array([label_map[i] for i in ids])
            export_method(points,ids,labels,dest,cfg,summaries)
            csv_save(info,dest/'segment_feature_scaling.csv')
            csv_save(pd.DataFrame(model.cluster_centers_,columns=cfg['segment_features']).rename_axis('class_id').reset_index(),dest/'cluster_centers_scaled.csv')
    print(f'Output: {out}')


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--input', type=Path)
    parser.add_argument('--output', type=Path)
    parser.add_argument('--methods', nargs='+', choices=['kmeans','hmm','cpd_kmeans'])
    args = parser.parse_args()
    cfg = CONFIG.copy()
    if args.input is not None:
        cfg['input_dir'] = str(args.input)
    if args.output is not None:
        cfg['output_dir'] = str(args.output)
    if args.methods is not None:
        cfg['methods'] = args.methods
    execute(cfg)


if __name__ == '__main__':
    main()
