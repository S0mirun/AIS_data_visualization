import copy
import sys
from pathlib import Path

WOP_DIR = Path(__file__).resolve().parent
PROJECT_DIR = WOP_DIR.parent
for _path in (PROJECT_DIR / 'classification', PROJECT_DIR / 'DXT_custom', PROJECT_DIR / 'raw_datas' / 'terrain'):
    if str(_path) not in sys.path:
        sys.path.append(str(_path))

METHODS = ('rot_threshold', 'curvature_threshold', 'hmm')

DEFAULTS = {
    'methods': list(METHODS),
    'ship_name': None,
    'input_dir': None,
    'input_pattern': '*_beathing.csv',
    'output_dir': None,
    'run_name': None,
    'target_ports': None,
    'target_routes': None,
    'csv_header': 'auto',
    'csv_encodings': ['utf-8-sig', 'cp932', 'utf-8'],
    'datetime_format': None,

    'cutoff_multiple_L': 3.0,
    'cutoff_crossing': 'first_entry',
    'berth_speed_kt': 0.5,
    'berth_min_tail_points': 3,
    'berth_max_spread_L': 0.2,
    'berth_override': {},
    'berth_fallback': None,

    'input_position_reference': 'gps_antenna',
    'position_reference': 'gps_antenna',
    'heading_column': 'ジャイロ方位',
    'heading_fallback': None,

    'max_gap_s': 180,
    'min_cog_speed_kt': 0.5,
    'min_cog_distance_m': 5.0,
    'max_position_speed_kt': 40.0,
    'detect_gyro_zero': True,
    'gyro_zero_tolerance_deg': 10.0,
    'detect_hold': True,
    'hold_min_duration_s': 30,
    'min_classified_points': 3,

    'smoothing_method': 'none',
    'smoothing_window_s': 300,
    'smoothing_order': 2,

    'rot_threshold_deg_min': 2.0,
    'rot_threshold_end_deg_min': 1.0,
    'curvature_threshold_1_m': 3.0e-4,
    'curvature_threshold_end_1_m': 1.5e-4,
    'hysteresis': False,

    'hmm_n_states': 2,
    'hmm_covariance': 'diag',
    'hmm_n_iter': 200,
    'hmm_restarts': 5,
    'hmm_tol': 1e-3,
    'hmm_standardize': True,
    'hmm_min_state_points': 3,
    'hmm_min_mean_gap_deg_min': 0.5,
    'seed': 42,

    'merge_gap_s': 0,
    'min_turn_duration_s': 0,
    'min_net_heading_change_deg': 0,
    'net_heading_change_basis': 'segment',

    'plot_routes': True,
    'plot_comparison': True,
    'plot_terrain': True,
    'map_frame': 'berth',
    'dpi': 180,
}

CHOICES = {
    'cutoff_crossing': ('first_entry', 'last_entry'),
    'berth_fallback': (None, 'last_point'),
    'input_position_reference': ('gps_antenna', 'midship'),
    'position_reference': ('gps_antenna', 'midship'),
    'smoothing_method': ('none', 'local_polynomial'),
    'net_heading_change_basis': ('segment', 'outer'),
    'map_frame': ('berth', 'north'),
}

POSITIVE = ('cutoff_multiple_L', 'berth_speed_kt', 'berth_max_spread_L', 'max_gap_s', 'max_position_speed_kt',
            'rot_threshold_deg_min', 'curvature_threshold_1_m', 'hmm_n_iter', 'hmm_restarts', 'dpi',
            'smoothing_window_s', 'min_classified_points', 'berth_min_tail_points')
NON_NEGATIVE = ('min_cog_speed_kt', 'min_cog_distance_m', 'merge_gap_s', 'min_turn_duration_s',
                'min_net_heading_change_deg', 'gyro_zero_tolerance_deg', 'hold_min_duration_s')


def make_config(**overrides):
    unknown = set(overrides) - set(DEFAULTS)
    if unknown:
        raise ValueError(f'未定義の設定項目です: {sorted(unknown)}')
    cfg = copy.deepcopy(DEFAULTS)
    cfg.update(overrides)
    if cfg['ship_name'] is None:
        from config import SHIP_NAME
        cfg['ship_name'] = SHIP_NAME
    validate(cfg)
    return cfg


def validate(cfg):
    if not cfg['methods'] or set(cfg['methods']) - set(METHODS):
        raise ValueError(f'methods は {METHODS} から1つ以上指定してください: {cfg["methods"]}')
    for key, allowed in CHOICES.items():
        if cfg[key] not in allowed:
            raise ValueError(f'{key} は {allowed} のいずれか: {cfg[key]}')
    for key in POSITIVE:
        if not cfg[key] > 0:
            raise ValueError(f'{key} は正の値にしてください: {cfg[key]}')
    for key in NON_NEGATIVE:
        if not cfg[key] >= 0:
            raise ValueError(f'{key} は0以上にしてください: {cfg[key]}')
    if cfg['hmm_n_states'] != 2:
        raise ValueError('hmm_n_states は2に固定されています')
    if cfg['input_position_reference'] == 'midship' and cfg['position_reference'] == 'gps_antenna':
        raise ValueError('船体中央に補正済みの入力をGPSアンテナ位置へ戻す処理には対応していません')
    if cfg['hysteresis']:
        for start, end in (('rot_threshold_deg_min', 'rot_threshold_end_deg_min'),
                           ('curvature_threshold_1_m', 'curvature_threshold_end_1_m')):
            if not 0 < cfg[end] <= cfg[start]:
                raise ValueError(f'{end} は0より大きく {start} 以下にしてください')


def load_ship(cfg):
    from ships import get_ship_status
    return get_ship_status(cfg['ship_name'])


def ship_output_dir(cfg):
    return PROJECT_DIR / 'output' / cfg['ship_name']


def csv_dir(cfg):
    return ship_output_dir(cfg) / 'stop_event' / 'csv'


def output_dir(cfg):
    out = Path(cfg['output_dir']).expanduser() if cfg['output_dir'] else ship_output_dir(cfg) / 'WOP_analysis'
    if cfg['run_name']:
        out = out / cfg['run_name']
    return out.resolve()


def relative_path(path):
    path = Path(path).resolve()
    try:
        return path.relative_to(PROJECT_DIR).as_posix()
    except ValueError:
        return path.as_posix()
