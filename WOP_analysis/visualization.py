import warnings
from dataclasses import replace

import numpy as np
from matplotlib.collections import LineCollection, PathCollection
from matplotlib.lines import Line2D
from matplotlib.patches import Patch, PathPatch
import matplotlib.pyplot as plt

from segmentation import KEEP, OUTSIDE, TURN, UNKNOWN
from preprocessing import run_indices

from classify_maneuvers import save_fig

COLORS = {KEEP: '#257de0', TURN: '#f47230', UNKNOWN: '#8a8a8a', OUTSIDE: '#b5b5b5'}
SHADE = {KEEP: .13, TURN: .32, UNKNOWN: .22}
METHOD_TITLES = {'rot_threshold': 'ROT threshold', 'curvature_threshold': 'Curvature threshold', 'hmm': '2-state HMM'}
INK, LAND, COAST = '#222222', '#e3e3e3', '#8c8c8c'


def map_xy(route, cfg):
    p = route.points
    u, v = route.frame.to_map(p['x_m'].to_numpy(), p['y_m'].to_numpy(), cfg['map_frame'])
    ok = p['position_ok'].to_numpy()
    return np.where(ok, u, np.nan), np.where(ok, v, np.nan)


def map_limits(u, v, radius, aspect):
    lo = np.array([min(np.nanmin(u), -radius), min(np.nanmin(v), -radius)])
    hi = np.array([max(np.nanmax(u), radius), max(np.nanmax(v), radius)])
    center, size = (lo + hi) / 2, (hi - lo) * 1.12
    width = max(size[0], size[1] * aspect)
    half = np.array([width, width / aspect]) / 2
    return center[0] - half[0], center[0] + half[0], center[1] - half[1], center[1] + half[1]


def terrain_shapes(frame, limits, cfg):
    if not cfg['plot_terrain']:
        return [], []
    import plot_terrain as terrain
    x0, x1, y0, y1 = limits
    s = np.linspace(0, 1, 21)
    u = np.r_[x0 + s * (x1 - x0), x0 + s * (x1 - x0), np.full(21, x0), np.full(21, x1)]
    v = np.r_[np.full(21, y0), np.full(21, y1), y0 + s * (y1 - y0), y0 + s * (y1 - y0)]
    lon, lat = frame.to_lonlat(*frame.from_map(u, v, cfg['map_frame']))
    pad_lat, pad_lon = 0.03 * np.ptp(lat), 0.03 * np.ptp(lon)
    bbox = lat.min() - pad_lat, lat.max() + pad_lat, lon.min() - pad_lon, lon.max() + pad_lon
    convert = lambda a, b: frame.lonlat_to_map(a, b, cfg['map_frame'])
    try:
        land = [terrain.polygon_path([convert(a, b) for a, b in rings]) for rings in terrain.iter_polygons(*bbox)]
        coast = [np.column_stack(convert(a, b)) for a, b in terrain.iter_curves(*bbox)]
    except FileNotFoundError as exc:
        warnings.warn(f'地形データがないため地形を描画しません: {exc}')
        return [], []
    return land, coast


def draw_track(ax, u, v, labels, run_id):
    located = np.isfinite(u) & np.isfinite(v)
    outside = labels == OUTSIDE
    inner = np.flatnonzero(located & ~outside)
    tail = np.flatnonzero(located & outside)
    if len(tail):
        joined = np.r_[inner[inner < tail[0]][-1:], tail]
        ax.plot(u[joined], v[joined], color=COLORS[OUTSIDE], ls='--', lw=1, zorder=3)
    for ix in run_indices(run_id, located & ~outside):
        for i, j in zip(ix[:-1], ix[1:]):
            pair = {labels[i], labels[j]}
            kind = UNKNOWN if UNKNOWN in pair else TURN if pair == {TURN} else KEEP
            ax.plot(u[[i, j]], v[[i, j]], color=COLORS[kind], ls=':' if kind == UNKNOWN else '-', lw=1.8, zorder=4)
    for kind, marker, size in ((KEEP, 'o', 13), (TURN, 'o', 20), (UNKNOWN, 'x', 16)):
        ix = inner[labels[inner] == kind]
        ax.scatter(u[ix], v[ix], s=size, marker=marker, color=COLORS[kind], lw=.9 if marker == 'x' else 0, zorder=5)


def candidate_style(row):
    color = {'WOP_candidate': '#111111', 'POP_candidate': '#8b1a1a'}[row.candidate_type]
    solid = row.segment_complete and not row.single_point
    return {'marker': '^' if row.candidate_type == 'WOP_candidate' else 'v', 'edgecolors': color,
            'facecolors': color if solid else 'white', 'linewidths': 1.2}


def draw_map(ax, route, result, limits, shapes, cfg, legend=True, labels_on=True):
    p = result.points
    u, v = map_xy(route, cfg)
    labels = p['label'].to_numpy()
    land, coast = shapes
    ax.set_facecolor('white')
    if land:
        ax.add_collection(PathCollection(land, facecolors=LAND, edgecolors='none', zorder=0))
    if coast:
        ax.add_collection(LineCollection(coast, colors=COAST, linewidths=.6, zorder=1))
    draw_track(ax, u, v, labels, p['run_id'].to_numpy())

    radius, angle = route.report['cutoff_distance_m'], np.linspace(0, 2 * np.pi, 361)
    ax.plot(radius * np.cos(angle), radius * np.sin(angle), color=INK, lw=.9, ls='-.', zorder=2)
    ax.scatter(0, 0, marker='x', color=INK, s=45, zorder=7)
    start = np.flatnonzero(np.isfinite(u))[0]
    ax.scatter(u[start], v[start], marker='o', facecolors='none', edgecolors=INK, s=80, zorder=7)
    if 'cutoff_x_m' in route.report:
        cu, cv = route.frame.to_map(route.report['cutoff_x_m'], route.report['cutoff_y_m'], cfg['map_frame'])
        ax.scatter(cu, cv, marker='s', facecolors='white', edgecolors=INK, s=38, zorder=7)
    for row in result.candidates.itertuples():
        i = row.point_index
        ax.scatter(u[i], v[i], s=62, zorder=8, **candidate_style(row))
    turns = result.segments[result.segments['label'] == TURN]
    if labels_on:
        for row in turns.itertuples():
            i = (row.start_index + row.end_index) // 2
            ax.annotate(str(row.turn_number), (u[i], v[i]), xytext=(11, 8), textcoords='offset points', fontsize=9,
                        color=INK, fontweight='bold', zorder=9,
                        bbox={'boxstyle': 'round,pad=.15', 'fc': 'white', 'ec': 'none', 'alpha': .75})
    ax.set_xlim(*limits[:2])
    ax.set_ylim(*limits[2:])
    ax.set_aspect('equal', adjustable='box')
    ax.grid(alpha=.15)
    suffix = 'berth frame' if cfg['map_frame'] == 'berth' else 'berth origin'
    names = ('x', 'y') if cfg['map_frame'] == 'berth' else ('East', 'North')
    ax.set(xlabel=f'{names[0]} ({suffix}) [m]', ylabel=f'{names[1]} ({suffix}) [m]')
    if legend:
        ax.legend(handles=map_legend(cfg), loc='upper center', bbox_to_anchor=(.5, -.09), ncol=4, fontsize=8,
                  frameon=False)


def map_legend(cfg):
    def point(marker, label, face='none', edge=INK, size=7):
        return Line2D([], [], marker=marker, ls='none', markerfacecolor=face, markeredgecolor=edge, ms=size, label=label)
    return [
        Line2D([], [], color=COLORS[KEEP], lw=2, marker='o', ms=4, label='Course keeping'),
        Line2D([], [], color=COLORS[TURN], lw=2, marker='o', ms=4, label='Course alteration'),
        Line2D([], [], color=COLORS[UNKNOWN], lw=1.5, ls=':', marker='x', ms=4, label='Unknown'),
        Line2D([], [], color=COLORS[OUTSIDE], lw=1.2, ls='--', label='Out of range'),
        point('^', 'WOP candidate', '#111111', '#111111'), point('v', 'POP candidate', '#8b1a1a', '#8b1a1a'),
        point('^', 'Hollow: incomplete / 1-point turn', 'white'), point('o', 'Start'),
        point('x', 'Berth B'), point('s', 'Cut-off point', 'white'),
        Line2D([], [], color=INK, lw=.9, ls='-.', label=f'{cfg["cutoff_multiple_L"]:g}L circle'),
        Patch(facecolor=LAND, edgecolor=COAST, label='Land')]


def label_bands(points):
    t = points['elapsed_s'].to_numpy() / 60
    labels, run = points['label'].to_numpy(), points['run_id'].to_numpy()
    contiguous = (run[1:] == run[:-1])
    middle = (t[1:] + t[:-1]) / 2
    step = np.median(np.diff(t)) / 2
    left = np.r_[t[0], np.where(contiguous, middle, np.maximum(middle, t[1:] - step))]
    right = np.r_[np.where(contiguous, middle, np.minimum(middle, t[:-1] + step)), t[-1]]
    change = np.flatnonzero((labels[1:] != labels[:-1]) | ~contiguous) + 1
    starts = np.r_[0, change]
    ends = np.r_[change - 1, len(t) - 1]
    return [(left[a], right[b], labels[a]) for a, b in zip(starts, ends) if labels[a] != OUTSIDE]


def draw_time_axes(axes, route, result, cfg):
    p = result.points
    t = p['elapsed_s'].to_numpy() / 60
    run = p['run_id'].to_numpy()
    included = p['included'].to_numpy()

    def line(ax, column, everywhere=False, **style):
        y = p[column].to_numpy(dtype=float)
        ok = np.isfinite(y) & (included | everywhere)
        for ix in run_indices(run, ok):
            ax.plot(t[ix], y[ix], **style)

    main = {'color': INK, 'lw': 1.1, 'marker': '.', 'ms': 4, 'zorder': 4}
    smoothed = cfg['smoothing_method'] != 'none'
    heading, rot, curvature, speed = axes
    line(heading, 'heading_unwrapped_deg', True, color='#9a9a9a', lw=.9, zorder=3)
    line(heading, 'heading_used_deg', **main)
    if smoothed:
        line(rot, 'rot_raw_deg_min', color='#9a9a9a', lw=.8, zorder=3)
    line(rot, 'rot_deg_min', **main)
    line(curvature, 'curvature_1_m', **main)
    line(speed, 'speed_kt', True, **main)
    line(speed, 'position_speed_kt', True, color='#777777', lw=1, ls='--', zorder=3)
    heading.set_ylabel('Gyro heading\n(unwrapped) [deg]')
    rot.set_ylabel('ROT [deg/min]')
    curvature.set_ylabel('Curvature [1/m]')
    speed.set_ylabel('Ground speed [kt]')
    curvature.ticklabel_format(axis='y', style='sci', scilimits=(-3, 3))

    def thresholds(ax, *values):
        for k, value in enumerate(values):
            for sign in (-1, 1):
                ax.axhline(sign * value, color='#a33', lw=.9, ls='--' if k == 0 else ':', zorder=2)

    handles = [Line2D([], [], color=INK, lw=1.1, label='Filtered (used)' if smoothed else 'Raw (used)')]
    if smoothed:
        handles.append(Line2D([], [], color='#9a9a9a', lw=.8, label='Raw'))
    threshold_handle = Line2D([], [], color='#a33', lw=.9, ls='--', label='Threshold')
    if result.method == 'rot_threshold':
        thresholds(rot, cfg['rot_threshold_deg_min'], *([cfg['rot_threshold_end_deg_min']] if cfg['hysteresis'] else []))
        handles.append(threshold_handle)
    if result.method == 'curvature_threshold':
        thresholds(curvature, cfg['curvature_threshold_1_m'],
                   *([cfg['curvature_threshold_end_1_m']] if cfg['hysteresis'] else []))
        curvature.legend(handles=[threshold_handle], fontsize=7, loc='upper left')
    if result.method == 'hmm' and 'state_means' in result.extras:
        states = result.extras['state_means'].set_index('label')['mean_abs_rot_deg_min']
        rot.set_title(f'HMM mean |ROT|: keeping {states[KEEP]:.2f}, alteration {states[TURN]:.2f} deg/min',
                      fontsize=8, loc='right', pad=3)
    rot.legend(handles=handles, fontsize=7, loc='upper left')
    speed.legend(handles=[Line2D([], [], color=INK, lw=1.1, label=f'Used ({p["speed_source"].iloc[0]})'),
                          Line2D([], [], color='#777777', lw=1, ls='--', label='From position')],
                 fontsize=7, loc='upper right')
    cut = route.report.get('cutoff_elapsed_s')
    for ax in axes:
        for a, b, label in label_bands(p):
            ax.axvspan(a, b, color=COLORS[label], alpha=SHADE[label], lw=0, zorder=0)
        for row in result.candidates.itertuples():
            wop = row.candidate_type == 'WOP_candidate'
            ax.axvline(t[row.point_index], color='#111111' if wop else '#8b1a1a', lw=.9, ls='-' if wop else '--', zorder=2)
        if cut is not None:
            ax.axvline(cut / 60, color=INK, lw=1.4, ls='-.', zorder=2)
        ax.grid(alpha=.15)
        ax.margins(x=.01)
    for row in result.segments[result.segments['label'] == TURN].itertuples():
        heading.annotate(str(row.turn_number), ((t[row.start_index] + t[row.end_index]) / 2, 1), xytext=(0, 3),
                         xycoords=('data', 'axes fraction'), textcoords='offset points', ha='center', fontsize=8,
                         fontweight='bold', color=INK)
    speed.set_xlabel('Elapsed time [min]   (vertical lines: solid WOP, dashed POP, dash-dot cut-off)')


def plot_route(route, result, limits, shapes, path, cfg):
    fig = plt.figure(figsize=(17, 9), layout='constrained')
    grid = fig.add_gridspec(4, 2, width_ratios=[1, 1.1])
    draw_map(fig.add_subplot(grid[:, 0]), route, result, limits, shapes, cfg)
    axes = [fig.add_subplot(grid[0, 1])]
    axes += [fig.add_subplot(grid[k, 1], sharex=axes[0]) for k in range(1, 4)]
    for ax in axes[:-1]:
        ax.tick_params(labelbottom=False)
    draw_time_axes(axes, route, result, cfg)
    title = f'{route.route_id} | {METHOD_TITLES[result.method]}'
    if result.status != 'ok':
        title += ' | NOT CLASSIFIED (see method_summary.csv)'
    fig.suptitle(title)
    save_fig(fig, path, cfg)


def plot_comparison(route, results, limits, shapes, path, cfg):
    n = len(results)
    fig = plt.figure(figsize=(6.2 * n, 9.2), layout='constrained')
    grid = fig.add_gridspec(2, n, height_ratios=[3.6, 1])
    band = fig.add_subplot(grid[1, :])
    for k, result in enumerate(results):
        ax = fig.add_subplot(grid[0, k])
        draw_map(ax, route, result, limits, shapes, cfg, legend=False)
        turns = int((result.segments['label'] == TURN).sum())
        kinds = result.candidates['candidate_type']
        unknown = int((result.points['label'] == UNKNOWN).sum())
        outside = int((result.points['label'] == OUTSIDE).sum())
        ax.set_title(f'{METHOD_TITLES[result.method]}{"" if result.status == "ok" else " (not classified)"}\n'
                     f'turns {turns}, WOP {(kinds == "WOP_candidate").sum()}, POP {(kinds == "POP_candidate").sum()}, '
                     f'unknown {unknown} pts, out of range {outside} pts', fontsize=10)
        for a, b, label in label_bands(result.points):
            band.barh(k, b - a, left=a, height=.62, color=COLORS[label], alpha=.9, lw=0)
        t = result.points['elapsed_s'].to_numpy() / 60
        for row in result.candidates.itertuples():
            wop = row.candidate_type == 'WOP_candidate'
            band.scatter(t[row.point_index], k + (-.4 if wop else .4), s=34, zorder=4, **candidate_style(row))
    if 'cutoff_elapsed_s' in route.report:
        band.axvline(route.report['cutoff_elapsed_s'] / 60, color=INK, lw=1.3, ls='-.')
    band.set_yticks(range(n), [METHOD_TITLES[r.method] for r in results])
    band.set_ylim(n - .4, -.6)
    band.set_xlabel('Elapsed time [min]')
    band.grid(axis='x', alpha=.15)
    fig.legend(handles=map_legend(cfg), loc='outside lower center', ncol=6, fontsize=8, frameon=False)
    fig.suptitle(route.route_id)
    save_fig(fig, path, cfg)


def route_result(result, route_id):
    pick = lambda d: d[d['route_id'] == route_id].reset_index(drop=True)
    return replace(result, points=pick(result.points), segments=pick(result.segments), candidates=pick(result.candidates))


def save_plots(routes, results, out, cfg):
    comparison = cfg['plot_comparison'] and len(results) > 1
    if not cfg['plot_routes'] and not comparison:
        return
    for route in routes:
        u, v = map_xy(route, cfg)
        radius = route.report['cutoff_distance_m']
        limits = map_limits(u, v, radius, .95)
        shapes = terrain_shapes(route.frame, limits, cfg)
        parts = [route_result(r, route.route_id) for r in results]
        name = f'{route.route_id}.png'
        if cfg['plot_routes']:
            for part in parts:
                folder = out / part.method / 'routes'
                folder.mkdir(parents=True, exist_ok=True)
                plot_route(route, part, limits, shapes, folder / name, cfg)
        if comparison:
            folder = out / 'comparison' / 'routes'
            folder.mkdir(parents=True, exist_ok=True)
            plot_comparison(route, parts, limits, shapes, folder / name, cfg)
