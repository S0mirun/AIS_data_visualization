import numpy as np
import pandas as pd

from config import BUOY_FILE

S57_COLOUR = {
    1: 'white', 2: 'black', 3: 'red', 4: 'green', 5: 'blue', 6: 'yellow',
    7: 'gray', 8: 'brown', 9: 'orange', 10: 'violet', 11: 'orange',
    12: 'magenta', 13: 'pink',
}
DEFAULT_COLOUR = 'gray'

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
    """ raw_datas/buoy_enriched.csv を読み，[longitude, latitude, face, edge] の DataFrame を返す（キャッシュ付き） """
    global _cache
    if _cache is not None:
        return _cache
    df = pd.read_csv(BUOY_FILE, encoding='utf-8-sig', dtype=str)
    df.columns = [c.strip() for c in df.columns]
    colour = df['COLOUR'] if 'COLOUR' in df.columns else pd.Series([None] * len(df))
    faces, edges = zip(*[_parse_colour(v) for v in colour]) if len(df) else ((), ())
    _cache = pd.DataFrame({
        'longitude': pd.to_numeric(df['lon'], errors='coerce'),
        'latitude':  pd.to_numeric(df['lat'], errors='coerce'),
        'face': faces,
        'edge': edges,
    }).dropna(subset=['longitude', 'latitude'])
    return _cache


def plot_buoys(ax, minlat, maxlat, minlong, maxlong, s=4, zorder=3):
    """ 指定範囲内のブイを ax に小さな点で描く．s は scatter のマーカー面積 [pt^2] """
    df = load_buoys()
    df = df[(df['latitude'] >= minlat) & (df['latitude'] <= maxlat) &
            (df['longitude'] >= minlong) & (df['longitude'] <= maxlong)]
    if len(df) == 0:
        return
    edges = [e if e is not None else 'black' for e in df['edge']]
    lw = [0.6 if e is not None else 0.2 for e in df['edge']]
    ax.scatter(df['longitude'], df['latitude'], s=s, c=list(df['face']),
               edgecolors=edges, linewidths=lw, marker='o', zorder=zorder)
