### ブイ・灯標（raw_datas/buoy/*.csv）の読み込みと描画
# CSV はファイルごとに列順・列の有無が異なるため，列名（latitude, longitude, COLOUR）で読む．
# COLOUR は S-57 の色コード．複数色（例 "6,2"）の場合は 1 色目を塗り，2 色目を縁取りにする．
import glob
import os

import numpy as np
import pandas as pd

from config import BUOY_DIR

# S-57 COLOUR コード → matplotlib の色
S57_COLOUR = {
    1: 'white', 2: 'black', 3: 'red', 4: 'green', 5: 'blue', 6: 'yellow',
    7: 'gray', 8: 'brown', 9: 'orange', 10: 'violet', 11: 'orange',
    12: 'magenta', 13: 'pink',
}
DEFAULT_COLOUR = 'gray'   # COLOUR 欄が空欄・不明なもの

_cache = None


def _parse_colour(value):
    """ "6,2" → ('yellow', 'black')，"3" → ('red', None)，空欄 → (gray, None) """
    if value is None or (isinstance(value, float) and np.isnan(value)):
        return DEFAULT_COLOUR, None
    codes = []
    for c in str(value).split(','):
        c = c.strip()
        if c.isdigit() and int(c) in S57_COLOUR:
            codes.append(S57_COLOUR[int(c)])
    if not codes:
        return DEFAULT_COLOUR, None
    return codes[0], (codes[1] if len(codes) > 1 else None)


def load_buoys():
    """ raw_datas/buoy/*.csv をすべて読み，[longitude, latitude, face, edge] の DataFrame を返す（キャッシュ付き） """
    global _cache
    if _cache is not None:
        return _cache
    frames = []
    for path in sorted(glob.glob(os.path.join(BUOY_DIR, '*.csv'))):
        df = pd.read_csv(path, encoding='utf-8-sig', dtype=str)
        df.columns = [c.strip() for c in df.columns]
        if 'latitude' not in df.columns or 'longitude' not in df.columns:
            print('load_buoys: skip (no latitude/longitude column) ' + path)
            continue
        colour = df['COLOUR'] if 'COLOUR' in df.columns else pd.Series([None] * len(df))
        faces, edges = zip(*[_parse_colour(v) for v in colour]) if len(df) else ((), ())
        frames.append(pd.DataFrame({
            'longitude': pd.to_numeric(df['longitude'], errors='coerce'),
            'latitude':  pd.to_numeric(df['latitude'],  errors='coerce'),
            'face': faces,
            'edge': edges,
        }))
    if frames:
        _cache = pd.concat(frames, ignore_index=True).dropna(subset=['longitude', 'latitude'])
    else:
        _cache = pd.DataFrame(columns=['longitude', 'latitude', 'face', 'edge'])
    return _cache


def plot_buoys(ax, minlat, maxlat, minlong, maxlong, s=4, zorder=3):
    """ 指定範囲内のブイを ax に小さな点で描く．s は scatter のマーカー面積 [pt^2] """
    df = load_buoys()
    df = df[(df['latitude'] >= minlat) & (df['latitude'] <= maxlat) &
            (df['longitude'] >= minlong) & (df['longitude'] <= maxlong)]
    if len(df) == 0:
        return
    # 単色は細い黒縁（白・黄でも見えるように），複数色は 2 色目で縁取り
    edges = [e if e is not None else 'black' for e in df['edge']]
    lw = [0.6 if e is not None else 0.2 for e in df['edge']]
    ax.scatter(df['longitude'], df['latitude'], s=s, c=list(df['face']),
               edgecolors=edges, linewidths=lw, marker='o', zorder=zorder)
