import hashlib
import re
from dataclasses import dataclass, field
from pathlib import Path

import pandas as pd

from settings import PROJECT_DIR, relative_path, ship_output_dir

from classify_maneuvers import numeric, parse_coord, read_csv, select_sensor


@dataclass
class RouteFile:
    route_id: str
    path: Path
    sha256: str
    duplicates: list = field(default_factory=list)


def missing_input_message(folder, cfg):
    return (f'{cfg["input_pattern"]} に一致する航跡CSVがありません: {folder}\n'
            f'  1. DXT_custom/config.py の SHIP_NAME を {cfg["ship_name"]} に設定する\n'
            '  2. DXT_custom/DXT.py の CSV_SW = 0 と ALL_FILE_READ = 0 を設定する\n'
            f'  3. cd {PROJECT_DIR / "DXT_custom"} && python DXT.py を実行する\n'
            '  別の場所にある場合は --input で指定してください')


def find_files(cfg):
    pattern = cfg['input_pattern']
    ports = set(cfg['target_ports'] or [])
    if cfg['input_dir']:
        root = Path(cfg['input_dir']).expanduser().resolve()
    else:
        root = ship_output_dir(cfg) / 'csv'
        if not ports and any((root / '_all').rglob(pattern)):
            root = root / '_all'
    if not root.is_dir():
        raise FileNotFoundError(missing_input_message(root, cfg))
    files = sorted(p for p in root.rglob(pattern) if p.is_file() and not p.name.startswith('._'))
    if ports:
        files = [p for p in files if p.parent.name in ports]
    if not files:
        raise FileNotFoundError(missing_input_message(root, cfg))
    return root, files


def discover_routes(cfg):
    root, files = find_files(cfg)
    by_hash = {}
    for path in files:
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        if digest in by_hash:
            by_hash[digest].duplicates.append(path)
        else:
            by_hash[digest] = RouteFile('', path, digest)
    routes = list(by_hash.values())
    stems = pd.Series([safe_name(r.path.stem) for r in routes])
    collision = stems.duplicated(keep=False)
    for route, stem, collide in zip(routes, stems, collision):
        prefix = '__'.join(route.path.relative_to(root).parent.parts)
        route.route_id = f'{safe_name(prefix)}__{stem}' if collide and prefix else stem
    if cfg['target_routes']:
        wanted = cfg['target_routes']
        routes = [r for r in routes if any(w in r.route_id for w in wanted)]
        if not routes:
            raise ValueError(f'target_routes に一致する航跡がありません: {wanted}')
    if len({r.route_id for r in routes}) != len(routes):
        raise ValueError('route_id が重複しています。入力ファイル名を確認してください')
    return root, routes


def safe_name(text):
    return re.sub(r'[^\w.-]', '_', text)


def input_fingerprint(routes):
    joined = '\n'.join(sorted(f'{r.route_id}:{r.sha256}' for r in routes))
    return hashlib.sha256(joined.encode('utf-8')).hexdigest()


def load_points(path, cfg):
    raw = read_csv(path, cfg)
    for col in {cfg['heading_column'], cfg['heading_fallback']} - {None}:
        raw[col] = numeric(raw[col]).replace(360.0, 0.0)
    df = pd.DataFrame({'source_row': raw['source_row']})
    text = raw['日付'].str.strip() + ' ' + raw['時刻'].str.strip()
    df['timestamp'] = pd.to_datetime(text, format=cfg['datetime_format'] or 'mixed', errors='coerce')
    df['lat_input'] = raw['緯度'].map(lambda v: parse_coord(v, True))
    df['lon_input'] = raw['経度'].map(lambda v: parse_coord(v, False))
    df['heading_deg'], df['heading_source'] = select_sensor(raw, cfg['heading_column'], cfg['heading_fallback'], True)
    df['gps_direction_deg'] = numeric(raw['GPS方位'])
    speed = numeric(raw['GPS船速'])
    df['gps_speed_kt'] = speed.where(speed.ge(0))
    df['log_speed_kt'] = numeric(raw['ログ船速'])
    report = {'source_file': relative_path(path), 'raw_rows': len(df),
              'invalid_timestamp_rows': int(df['timestamp'].isna().sum())}
    df = df.dropna(subset=['timestamp'])
    incomplete = df[['lat_input', 'lon_input', 'heading_deg']].isna().any(axis=1)
    df = df.assign(_incomplete=incomplete).sort_values(['timestamp', '_incomplete'], kind='stable')
    n = len(df)
    df = df.drop_duplicates('timestamp', keep='first').drop(columns='_incomplete').reset_index(drop=True)
    report['duplicate_timestamp_rows'] = n - len(df)
    return df, report
