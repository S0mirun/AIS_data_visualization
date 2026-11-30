"""国土数値情報 C23 海岸線ポリゴン（このフォルダの CSV）の描画モジュール

このファイル単体で完結する（このフォルダごとコピーすれば他のプロジェクトでも使える）。
  - 地形データ : このフォルダの polygon_metadata.csv と各地域 CSV（polygon_id,ring_id,lat,lon）
  - 手動海岸線 : manual/*.csv（lat,lon の折れ線）。両端を既存の海岸線上に置くと，その間の海岸線を置き換える
  - キャッシュ : cache/terrain_polygons.npz（初回・データ更新時に自動作成）
必要なライブラリ: numpy, pandas, matplotlib, shapely(>=2.0)

主な関数
  plot_terrain(ax, lat_min, lat_max, lon_min, lon_max, ...) : 陸地の塗りと海岸線を描く
  draw_terrain(ax, bbox=(min_lon, min_lat, max_lon, max_lat), ...) : 陸地の塗りを描く（旧版互換）
  iter_polygons(...) / iter_curves(...) : 範囲内の陸地ポリゴン / 海岸線の座標を返す
"""
import math
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
import shapely
from shapely import GeometryType
from matplotlib.collections import LineCollection, PathCollection
from matplotlib.path import Path as MplPath

DATA_DIR   = Path(__file__).resolve().parent
MANUAL_DIR = DATA_DIR / 'manual'
CACHE_FILE = DATA_DIR / 'cache' / 'terrain_polygons.npz'

_CACHE_VERSION = 1
_DATA = None

# 手動海岸線の組み込みに使う定数 [deg]
_GRID      = 1e-9   # 重ね合わせ演算の座標グリッド
_MARGIN    = 0.002  # 手動線の周囲で既存の海岸線を切り出す幅
_SNAP_WARN = 5e-5   # 手動線の端点が既存の海岸線からこれ以上離れていたら警告（約5 m）
_SNAP_MAX  = 5e-4   # これ以上離れていたらそのファイルを読み込まない（約50 m）
_SIDE_EPS  = 2e-5   # 陸側の自動判定に使うオフセット
_FACE_EPS  = 1e-7   # 面の陸/海の判定に使うオフセット


#%% ファイル
def _source_files():
    meta_file = DATA_DIR / 'polygon_metadata.csv'
    if not meta_file.exists():
        raise FileNotFoundError(f'polygon_metadata.csv が見つかりません: {meta_file}')
    regions = pd.read_csv(meta_file, usecols=['region'])['region'].unique().tolist()
    return meta_file, regions, [DATA_DIR / (r + '.csv') for r in regions]


def _manual_files():
    return sorted(MANUAL_DIR.glob('*.csv')) if MANUAL_DIR.is_dir() else []


#%% 手動海岸線の組み込み
class ManualLineSkipped(ValueError):
    pass


def _offset_points(xy, eps):
    d = np.diff(xy, axis=0)
    n = np.hypot(d[:, 0], d[:, 1])
    d, mid = d[n > 0] / n[n > 0, None], ((xy[:-1] + xy[1:]) / 2)[n > 0]
    normal = np.column_stack([-d[:, 1], d[:, 0]])
    return mid + eps * normal, mid - eps * normal


def _self_crossings(xy):
    """自己交差している区間を CSV の行番号（ヘッダ=1行目）で返す"""
    msgs = [f'{i + 2}行目と{i + 3}行目が同じ点です' for i in range(len(xy) - 1) if np.array_equal(xy[i], xy[i + 1])]
    segs = shapely.linestrings(np.stack([xy[:-1], xy[1:]], axis=1))
    tree = shapely.STRtree(segs)
    for i, j in zip(*tree.query(segs, predicate='intersects')):
        if j > i + 1:
            p = shapely.get_coordinates(shapely.intersection(segs[i], segs[j]))[0]
            msgs.append(f'{i + 2}-{i + 3}行目の区間と {j + 2}-{j + 3}行目の区間が交差 (lat={p[1]:.8f}, lon={p[0]:.8f})')
    return msgs or ['（交差箇所を特定できませんでした）']


def _apply_manual_line(polys, approx, region, path):
    name = path.name
    xy = pd.read_csv(path)[['lon', 'lat']].to_numpy(dtype=float)
    if len(xy) < 2:
        raise ValueError(f'{path}: 手動海岸線は2点以上の折れ線にしてください')
    line = shapely.LineString(xy)
    if not line.is_simple:
        raise ValueError(f'{path}: 手動海岸線が自己交差しています。ファイルを修正してください\n  '
                         + '\n  '.join(_self_crossings(xy)))

    minx, miny, maxx, maxy = line.bounds
    box = (minx - _MARGIN, miny - _MARGIN, maxx + _MARGIN, maxy + _MARGIN)
    idx = shapely.STRtree(polys).query(shapely.box(*box))
    idx = idx[~approx[idx]]
    land = shapely.union_all(shapely.clip_by_rect(polys[idx], *box))
    coast = shapely.boundary(land)

    # 端点を既存の海岸線上に移す
    for k in (0, -1):
        p = shapely.Point(xy[k])
        dist = shapely.distance(coast, p)
        row = 2 if k == 0 else len(xy) + 1
        if dist > _SNAP_MAX:
            raise ManualLineSkipped(f'{path}: {row}行目の端点 (lat={xy[k][1]:.8f}, lon={xy[k][0]:.8f}) が既存の海岸線から '
                                    f'{dist * 1e5:.0f} m 程度離れています。端点を海岸線上に置いてください')
        if dist > _SNAP_WARN:
            warnings.warn(f'{name}: {row}行目の端点が既存の海岸線から {dist * 1e5:.0f} m 程度離れています（海岸線上に移して組み込みます）')
        xy[k] = shapely.get_coordinates(shapely.shortest_line(coast, p))[0]
    line = shapely.LineString(xy)

    # 陸側（進行方向の左/右）を既存の地形から判定
    left, right = _offset_points(xy, _SIDE_EPS)
    l_in, r_in = shapely.contains_xy(land, left), shapely.contains_xy(land, right)
    vote = int(np.sum(r_in & ~l_in)) - int(np.sum(l_in & ~r_in))
    if vote == 0:
        raise ValueError(f'{path}: 陸側を判定できません。手動線の一部を既存の海岸線に重ねてください')
    land_is_right = vote > 0

    # 既存の海岸線・切り出し枠・手動線で面を分割し，手動線に接する面は手動線の向きで陸/海を決める
    noded = shapely.union_all([coast, shapely.boundary(shapely.box(*box)), line], grid_size=_GRID)
    faces = np.array(shapely.get_parts(shapely.polygonize(shapely.get_parts(noded))))
    old_land = shapely.contains_xy(land, shapely.get_coordinates(shapely.point_on_surface(faces)))
    new_land = old_land.copy()
    left, right = _offset_points(xy, _FACE_EPS)
    tree = shapely.STRtree(faces)
    land_votes, sea_votes = np.zeros(len(faces), int), np.zeros(len(faces), int)
    for pts, is_land in ((right, land_is_right), (left, not land_is_right)):
        hit = tree.query(shapely.points(pts), predicate='within')[1]
        np.add.at(land_votes if is_land else sea_votes, hit, 1)
    touched = (land_votes + sea_votes) > 0
    if np.any(touched & (land_votes > 0) & (sea_votes > 0)):
        raise ValueError(f'{path}: 手動線の両側が同じ面になり，陸と海を分けられません。'
                         '両端が既存の海岸線に届いているか確認してください')
    new_land[touched] = land_votes[touched] >= sea_votes[touched]

    to_sea  = shapely.union_all(faces[old_land & ~new_land], grid_size=_GRID)
    to_land = shapely.union_all(faces[~old_land & new_land], grid_size=_GRID)

    polys, approx, region, cand = list(polys), list(approx), list(region), list(idx)
    if not shapely.is_empty(to_sea):
        for i in cand:
            if shapely.intersects(polys[i], to_sea):
                polys[i] = shapely.difference(polys[i], to_sea, grid_size=_GRID)
    for part in shapely.get_parts(to_land):
        near = [i for i in cand if shapely.intersects(polys[i], shapely.buffer(part, 10 * _GRID))]
        polys.append(shapely.union_all([polys[i] for i in near] + [part], grid_size=_GRID))
        approx.append(False)
        region.append(region[near[0]] if near else -1)
        cand = [i for i in cand if i not in near] + [len(polys) - 1]
        for i in near:
            polys[i] = None
    print(f'terrain manual: {name} を組み込みました（陸地化 {int(np.sum(~old_land & new_land))} 面, 海域化 {int(np.sum(old_land & ~new_land))} 面）')

    out_p, out_a, out_r = [], [], []
    for g, a, r in zip(polys, approx, region):
        if g is None:
            continue
        parts = shapely.get_parts(g)
        parts = parts[(shapely.get_type_id(parts) == 3) & ~shapely.is_empty(parts)]
        out_p.extend(parts)
        out_a.extend([a] * len(parts))
        out_r.extend([r] * len(parts))
    return np.array(out_p, dtype=object), np.array(out_a, dtype=bool), np.array(out_r, dtype=np.int64)


#%% キャッシュ
def _read_base():
    meta_file, regions, files = _source_files()
    meta = pd.read_csv(meta_file)
    approx_key = set(zip(meta.loc[meta['status'] == 'approximate_gap', 'region'],
                         meta.loc[meta['status'] == 'approximate_gap', 'polygon_id']))

    coords, ring_starts, poly_starts, approx, region = [], [], [], [], []
    n_pts, n_ring = 0, 0
    for k, (reg, f) in enumerate(zip(regions, files)):
        df = pd.read_csv(f, dtype={'polygon_id': np.int64, 'ring_id': np.int64, 'lat': float, 'lon': float})
        df = df.sort_values(['polygon_id', 'ring_id'], kind='stable')
        pid = df['polygon_id'].to_numpy()
        rid = df['ring_id'].to_numpy()
        r_brk = np.flatnonzero(np.r_[True, (pid[1:] != pid[:-1]) | (rid[1:] != rid[:-1])])
        p_brk = np.flatnonzero(np.r_[True, pid[r_brk][1:] != pid[r_brk][:-1]])
        coords.append(df[['lon', 'lat']].to_numpy())
        ring_starts.append(r_brk + n_pts)
        poly_starts.append(p_brk + n_ring)
        approx.append(np.array([(reg, p) in approx_key for p in pid[r_brk][p_brk]], dtype=bool))
        region.append(np.full(len(p_brk), k, dtype=np.int64))
        n_pts += len(df)
        n_ring += len(r_brk)

    coords = np.concatenate(coords)
    ring_offsets = np.r_[np.concatenate(ring_starts), n_pts]
    poly_offsets = np.r_[np.concatenate(poly_starts), n_ring]
    polys = shapely.from_ragged_array(GeometryType.POLYGON, np.ascontiguousarray(coords, dtype=float),
                                      (ring_offsets.astype(np.int64), poly_offsets.astype(np.int64)))
    return polys, np.concatenate(approx), np.concatenate(region), regions


def _build_cache():
    polys, approx, region, regions = _read_base()
    manual = _manual_files()
    for f in manual:
        try:
            polys, approx, region = _apply_manual_line(polys, approx, region, f)
        except ManualLineSkipped as e:
            warnings.warn(f'{e}\n  → {f.name} は読み込まずに続行します')
    _, coords, (ring_offsets, poly_offsets) = shapely.to_ragged_array(polys)

    CACHE_FILE.parent.mkdir(parents=True, exist_ok=True)
    np.savez(CACHE_FILE, version=_CACHE_VERSION, coords=coords,
             ring_offsets=ring_offsets, poly_offsets=poly_offsets,
             approx=approx, region=region, sources=np.array(regions, dtype=str),
             manual=np.array([f.name for f in manual], dtype=str))


def _cache_is_stale():
    if not CACHE_FILE.exists():
        return True
    manual = _manual_files()
    with np.load(CACHE_FILE) as d:
        if 'version' not in d.files or int(d['version']) != _CACHE_VERSION:
            return True
        if list(d['manual']) != [f.name for f in manual]:
            return True
    t_cache = CACHE_FILE.stat().st_mtime
    meta_file, _, files = _source_files()
    return any(f.stat().st_mtime > t_cache for f in [meta_file] + files + manual)


def check_manual():
    """manual/*.csv を1ファイルずつ検査し，問題のあるファイルと内容を表示する。全て OK なら True"""
    polys, approx, region, _ = _read_base()
    ok = True
    for f in _manual_files():
        try:
            with warnings.catch_warnings(record=True) as w:
                warnings.simplefilter('always', UserWarning)
                _apply_manual_line(polys, approx, region, f)
            print(f'[OK]    {f.name}' + ''.join(f'\n        注意: {x.message}' for x in w if issubclass(x.category, UserWarning)))
        except ManualLineSkipped as e:
            ok = False
            print(f'[SKIP]  {e}')
        except ValueError as e:
            ok = False
            print(f'[ERROR] {e}')
    return ok


def rebuild_cache():
    """キャッシュを強制的に作り直す"""
    global _DATA
    _DATA = None
    _build_cache()
    return _load()


def _load():
    global _DATA
    if _DATA is None:
        if _cache_is_stale():
            print('building terrain cache (first time only) ...')
            _build_cache()
        with np.load(CACHE_FILE) as d:
            c = np.ascontiguousarray
            polys = shapely.from_ragged_array(GeometryType.POLYGON, c(d['coords'], dtype=float),
                                              (c(d['ring_offsets'], dtype=np.int64), c(d['poly_offsets'], dtype=np.int64)))
            approx = d['approx']
            region = d['region']
            sources = list(d['sources'])
        _DATA = {'polys': polys, 'tree': shapely.STRtree(polys), 'approx': approx,
                 'region': region, 'sources': sources}
    return _DATA


#%% 範囲の切り出し
def _auto_tolerance(lat_min, lat_max, lon_min, lon_max):
    span = max(lat_max - lat_min, lon_max - lon_min)
    return 0.0 if span <= 0.5 else span * 1e-4


def _land(lat_min, lat_max, lon_min, lon_max, tolerance=None, include_approximate=False, regions=None):
    d = _load()
    idx = d['tree'].query(shapely.box(lon_min, lat_min, lon_max, lat_max))
    if not include_approximate:
        idx = idx[~d['approx'][idx]]
    if regions is not None:
        if isinstance(regions, str):
            regions = [regions]
        keep = [k for k, s in enumerate(d['sources']) if s in regions]
        idx = idx[np.isin(d['region'][idx], keep)]
    if tolerance is None:
        tolerance = _auto_tolerance(lat_min, lat_max, lon_min, lon_max)
    m = 2 * tolerance
    geoms = shapely.clip_by_rect(d['polys'][np.sort(idx)], lon_min - m, lat_min - m, lon_max + m, lat_max + m)
    if tolerance > 0:
        geoms = shapely.simplify(geoms, tolerance, preserve_topology=False)
    return geoms[~shapely.is_empty(geoms)]


def _parts(geoms, type_ids):
    parts = shapely.get_parts(shapely.get_parts(geoms))
    return parts[np.isin(shapely.get_type_id(parts), type_ids)]


def _polygons_ragged(lat_min, lat_max, lon_min, lon_max, tolerance=None, include_approximate=False, regions=None):
    geoms = shapely.clip_by_rect(_land(lat_min, lat_max, lon_min, lon_max, tolerance, include_approximate, regions),
                                 lon_min, lat_min, lon_max, lat_max)
    polys = _parts(geoms, [3])
    polys = shapely.orient_polygons(polys[~shapely.is_empty(polys)], exterior_cw=False)
    if len(polys) == 0:
        return np.empty((0, 2)), np.zeros(1, dtype=np.int64), np.zeros(1, dtype=np.int64)
    _, coords, (ring_off, poly_off) = shapely.to_ragged_array(polys)
    return coords, ring_off, poly_off


def _curves_ragged(lat_min, lat_max, lon_min, lon_max, tolerance=None, include_approximate=False, regions=None):
    lines = shapely.clip_by_rect(shapely.boundary(_land(lat_min, lat_max, lon_min, lon_max, tolerance, include_approximate, regions)),
                                 lon_min, lat_min, lon_max, lat_max)
    lines = _parts(lines, [1, 2])
    lines = lines[~shapely.is_empty(lines)]
    if len(lines) == 0:
        return np.empty((0, 2)), np.zeros(1, dtype=np.int64)
    _, coords, (line_off,) = shapely.to_ragged_array(shapely.force_2d(lines.astype(object)))
    return coords, line_off


#%% 公開関数
def iter_polygons(lat_min, lat_max, lon_min, lon_max, tolerance=None, include_approximate=False, regions=None):
    """範囲内の陸地ポリゴンを [(lon, lat)外周, (lon, lat)穴, ...] の形で1つずつ返す"""
    coords, ring_off, poly_off = _polygons_ragged(lat_min, lat_max, lon_min, lon_max, tolerance, include_approximate, regions)
    for p in range(len(poly_off) - 1):
        yield [(coords[ring_off[r]:ring_off[r + 1], 0], coords[ring_off[r]:ring_off[r + 1], 1])
               for r in range(poly_off[p], poly_off[p + 1])]


def iter_curves(lat_min, lat_max, lon_min, lon_max, tolerance=None, include_approximate=False, regions=None):
    """範囲内の海岸線を (lon, lat) の配列の組で1本ずつ返す"""
    coords, off = _curves_ragged(lat_min, lat_max, lon_min, lon_max, tolerance, include_approximate, regions)
    for i in range(len(off) - 1):
        yield coords[off[i]:off[i + 1], 0], coords[off[i]:off[i + 1], 1]


def polygon_path(rings):
    verts = np.concatenate([np.column_stack(r) for r in rings])
    lens = np.array([len(r[0]) for r in rings])
    return MplPath(verts, _path_codes(np.r_[0, np.cumsum(lens)]))


def _path_codes(ring_off):
    codes = np.full(ring_off[-1], MplPath.LINETO, dtype=np.uint8)
    codes[ring_off[:-1]] = MplPath.MOVETO
    codes[ring_off[1:] - 1] = MplPath.CLOSEPOLY
    return codes


def plot_terrain(ax, lat_min, lat_max, lon_min, lon_max, color='k', lw=0.5, zorder=1,
                 facecolor='lightgray', tolerance=None, include_approximate=False, regions=None, **kwargs):
    """陸地を facecolor で塗り，海岸線を color で描く（None でそれぞれ省略）。描いた海岸線の本数を返す"""
    if facecolor is not None:
        coords, ring_off, _ = _polygons_ragged(lat_min, lat_max, lon_min, lon_max, tolerance, include_approximate, regions)
        if len(coords):
            ax.add_collection(PathCollection([MplPath(coords, _path_codes(ring_off))], facecolors=facecolor,
                                             edgecolors='none', zorder=zorder, **kwargs))
    n = 0
    if color is not None:
        coords, off = _curves_ragged(lat_min, lat_max, lon_min, lon_max, tolerance, include_approximate, regions)
        segs = np.split(coords, off[1:-1])
        n = len(off) - 1
        if n:
            ax.add_collection(LineCollection(segs, colors=color, linewidths=lw, zorder=zorder, **kwargs))
    return n


def draw_terrain(ax, bbox=None, regions=None, facecolor='lightgray', edgecolor='none', linewidth=0.3,
                 include_approximate=False, min_area_deg2=0.0, tolerance=None):
    """旧版互換: bbox=(min_lon, min_lat, max_lon, max_lat)。regions は 'Honsyu', 'Islands/Seto_Inland_Sea' 等。
    min_area_deg2 は外接矩形の面積がこれ未満のポリゴンを省く表示用フィルタ。"""
    d = _load()
    if bbox is None:
        x0, y0, x1, y1 = shapely.total_bounds(d['polys'])
    else:
        x0, y0, x1, y1 = bbox
    geoms = _land(y0, y1, x0, x1, tolerance, include_approximate, regions)
    if min_area_deg2 > 0:
        b = shapely.bounds(geoms)
        geoms = geoms[(b[:, 2] - b[:, 0]) * (b[:, 3] - b[:, 1]) >= min_area_deg2]
    polys = shapely.orient_polygons(_parts(shapely.clip_by_rect(geoms, x0, y0, x1, y1), [3]), exterior_cw=False)
    paths = []
    if len(polys):
        _, coords, (ring_off, _) = shapely.to_ragged_array(polys)
        paths = [MplPath(coords, _path_codes(ring_off))]
    collection = PathCollection(paths, facecolors=facecolor, edgecolors=edgecolor, linewidths=linewidth)
    ax.add_collection(collection)
    ax.set_xlim(x0, x1)
    ax.set_ylim(y0, y1)
    return collection


if __name__ == '__main__':
    import sys
    import matplotlib.pyplot as plt
    if '--check' in sys.argv:   # python plot_terrain.py --check : manual/*.csv の検査のみ
        sys.exit(0 if check_manual() else 1)
    # 例: 水島。範囲は (min_lon, min_lat, max_lon, max_lat)
    bbox = (133.60, 34.45, 133.80, 34.60)
    fig, ax = plt.subplots(figsize=(9, 8))
    plot_terrain(ax, bbox[1], bbox[3], bbox[0], bbox[2])
    ax.set_xlim(bbox[0], bbox[2])
    ax.set_ylim(bbox[1], bbox[3])
    ax.set_aspect(1 / math.cos(math.radians((bbox[1] + bbox[3]) / 2)))
    ax.set_xlabel('Longitude (deg)')
    ax.set_ylabel('Latitude (deg)')
    plt.show()
