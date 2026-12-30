import importlib.metadata
import json
import platform

import pandas as pd

from settings import METHODS, relative_path
from segmentation import summarize, turn_overlaps

from classify_maneuvers import csv_save

DISPLAY_KEYS = ('methods', 'plot_routes', 'plot_comparison', 'plot_terrain', 'map_frame', 'dpi', 'run_name', 'output_dir')
PACKAGES = ('numpy', 'pandas', 'scipy', 'matplotlib', 'pyproj', 'scikit-learn', 'hmmlearn', 'shapely')


class OutputConflict(RuntimeError):
    pass


def package_versions():
    versions = {'python': platform.python_version()}
    for name in PACKAGES:
        try:
            versions[name] = importlib.metadata.version(name)
        except importlib.metadata.PackageNotFoundError:
            versions[name] = None
    return versions


def analysis_settings(cfg):
    settings = {k: v for k, v in cfg.items() if k not in DISPLAY_KEYS}
    settings['input_dir'] = None
    return json.loads(json.dumps(settings, ensure_ascii=False))


def build_record(cfg, ship, input_root, fingerprint):
    return {'config': cfg, 'input_root': relative_path(input_root), 'input_fingerprint': fingerprint,
            'ship': {'name': ship.name, 'Lpp_m': ship.Lpp, 'B_m': ship.B, 'X_gps_m': ship.X_gps, 'Y_gps_m': ship.Y_gps,
                     'gps_assumed_midship': ship.gps_assumed_midship, 'speed_source': ship.speed_source},
            'versions': package_versions()}


def read_previous(out):
    path = out / 'config.json'
    if not path.exists():
        return None
    try:
        return json.loads(path.read_text(encoding='utf-8'))
    except ValueError:
        return {}


def prepare_output(out, record, cfg, overwrite):
    previous = read_previous(out)
    if previous is None and out.exists() and any(out.iterdir()) and not overwrite:
        raise OutputConflict(f'出力先に config.json のない既存ファイルがあります: {out}\n--run-name または --overwrite を指定してください')
    same = previous is not None and previous.get('input_fingerprint') == record['input_fingerprint'] \
        and previous.get('ship') == record['ship'] \
        and analysis_settings(previous.get('config', {})) == analysis_settings(cfg)
    if previous is not None and not same and not overwrite:
        raise OutputConflict(f'出力先に設定または入力の異なる結果があります: {out}\n'
                             '--run-name で別の出力先にするか、--overwrite で上書きしてください')
    out.mkdir(parents=True, exist_ok=True)
    earlier = previous.get('config', {}).get('methods', []) if same else []
    record = {**record, 'config': {**cfg, 'methods': [m for m in METHODS if m in cfg['methods'] or m in earlier]}}
    (out / 'config.json').write_text(json.dumps(record, ensure_ascii=False, indent=2), encoding='utf-8')
    stale = [m for m in METHODS if not same and m not in cfg['methods'] and (out / m).is_dir()]
    if stale:
        print(f'WARNING: 以前の設定による結果が残っています: {stale}')
    return same


def save_inputs(out, reports, points):
    csv_save(pd.DataFrame(reports), out / 'input_report.csv')
    if points is not None:
        csv_save(points, out / 'preprocessed_points.csv')


def save_method(result, out):
    folder = out / result.method
    folder.mkdir(parents=True, exist_ok=True)
    csv_save(result.points, folder / 'classified_points.csv')
    csv_save(result.segments, folder / 'classified_segments.csv')
    csv_save(result.candidates, folder / 'wop_pop.csv')
    csv_save(result.log, folder / 'postprocess_log.csv')
    for name, table in result.extras.items():
        csv_save(table, folder / f'{name}.csv')


def save_summary(results, out, keep_previous):
    table = pd.DataFrame([summarize(r) for r in results])
    path = out / 'method_summary.csv'
    if keep_previous and path.exists():
        old = pd.read_csv(path, encoding='utf-8-sig')
        old = old[~old['method'].isin(table['method'])]
        if len(old):
            table = pd.concat([old, table], ignore_index=True)
    table = table.sort_values('method', key=lambda s: s.map(METHODS.index)).reset_index(drop=True)
    csv_save(table, path)
    if len(results) > 1:
        folder = out / 'comparison'
        folder.mkdir(exist_ok=True)
        csv_save(turn_overlaps(results), folder / 'turn_overlap.csv')
    return table
