import math

import numpy as np
import matplotlib.pyplot as plt

from terrain import plot_terrain

STYLES = {
    'unknown'   : dict(marker='x', color='#6b6b6b', s=45, linewidths=1.6),
    'waiting'   : dict(marker='^', color='#1b9e77', s=50, edgecolors='white', linewidths=0.6),
    'anchoring' : dict(marker='s', color='#f47230', s=42, edgecolors='white', linewidths=0.6),
    'berthed'   : dict(marker='o', color='#257de0', s=48, edgecolors='white', linewidths=0.6),
}


def OUTPUT_STOP_MAP(df_stops, port, filename):
    lat, lon = df_stops['latitude'], df_stops['longitude']
    if port.type == 'all':
        pad = max(0.05 * max(np.ptp(lat), np.ptp(lon)), 0.05)
        box = lat.min() - pad, lat.max() + pad, lon.min() - pad, lon.max() + pad
    else:
        box = port.minY_lat, port.maxY_lat, port.minY_long, port.maxY_long
    fig, ax = plt.subplots(figsize=(10, 8), dpi=150, layout='constrained')
    plot_terrain(ax, *box, color='0.4', lw=0.5, zorder=0)
    for name, style in STYLES.items():
        d = df_stops[df_stops['stop_type'] == name]
        ax.scatter(d['longitude'], d['latitude'], label=f'{name} ({len(d)})', zorder=3, **style)
    ax.set_xlim(box[2], box[3])
    ax.set_ylim(box[0], box[1])
    ax.set_aspect(1 / math.cos(math.radians((box[0] + box[1]) / 2)))
    ax.set_xlabel('Longitude [deg]')
    ax.set_ylabel('Latitude [deg]')
    ax.ticklabel_format(useOffset=False)
    ax.tick_params(axis='x', rotation=45)
    ax.set_title(f"Stop events: {port.name.strip('_')}")
    ax.legend(loc='upper left', bbox_to_anchor=(1.01, 1), markerscale=1, borderaxespad=0)
    fig.savefig(filename)
    plt.close(fig)
