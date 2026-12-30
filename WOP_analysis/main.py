import argparse
import json
import sys

import settings
from settings import METHODS, load_ship, make_config, output_dir

import pandas as pd

from io_data import discover_routes, input_fingerprint
from preprocessing import RouteExcluded, prepare_route
from segmentation import run_method
from export_results import OutputConflict, build_record, prepare_output, save_inputs, save_method, save_summary
from visualization import save_plots


def run(cfg, overwrite=False):
    ship = load_ship(cfg)
    root, files = discover_routes(cfg)
    out = output_dir(cfg)
    if out == root or root in out.parents:
        raise ValueError('output_dir は入力ディレクトリの外に設定してください')
    if 'hmm' in cfg['methods']:
        import hmmlearn  # noqa: F401
    record = build_record(cfg, ship, root, input_fingerprint(files))
    same = prepare_output(out, record, cfg, overwrite)

    routes, reports = [], []
    for item in files:
        try:
            route = prepare_route(item, cfg, ship)
            routes.append(route)
            reports.append(route.report)
            print(f'{item.route_id}: 分類対象 {route.report["classifiable_points"]} 点')
        except RouteExcluded as exc:
            reports.append(exc.report)
            print(f'{item.route_id}: 除外 ({exc.reason})')
        except (ValueError, OSError, pd.errors.ParserError) as exc:
            reports.append({'ship_name': ship.name, 'route_id': item.route_id, 'status': 'error', 'reason': str(exc),
                            'source_file': settings.relative_path(item.path)})
            print(f'{item.route_id}: 読込エラー ({exc})')
    if not routes:
        save_inputs(out, reports, None)
        raise ValueError(f'分類できる航跡がありません。{out / "input_report.csv"} を確認してください')
    points = pd.concat([r.points for r in routes], ignore_index=True)
    save_inputs(out, reports, points)

    results = []
    for method in cfg['methods']:
        result = run_method(points, method, cfg)
        save_method(result, out)
        results.append(result)
        if result.status != 'ok':
            print(f'WARNING: {method}: {result.message}')
    summary = save_summary(results, out, same)
    save_plots(routes, results, out, cfg)
    print(summary[['method', 'status', 'n_turns', 'n_wop', 'n_pop', 'n_unknown_points']].to_string(index=False))
    print(f'Output: {out}')
    return routes, results, out


def parse_setting(text):
    key, sep, value = text.partition('=')
    if not sep:
        raise argparse.ArgumentTypeError(f'KEY=VALUE の形式で指定してください: {text}')
    try:
        return key.strip(), json.loads(value)
    except json.JSONDecodeError:
        return key.strip(), value


def parse_args(argv=None):
    parser = argparse.ArgumentParser(description='保針・変針区間の分類とWOP/POP候補の抽出')
    parser.add_argument('--methods', nargs='+', choices=METHODS)
    parser.add_argument('--ship')
    parser.add_argument('--input')
    parser.add_argument('--output')
    parser.add_argument('--ports', nargs='+')
    parser.add_argument('--routes', nargs='+')
    parser.add_argument('--run-name')
    parser.add_argument('--overwrite', action='store_true')
    parser.add_argument('--no-plots', action='store_true')
    parser.add_argument('--set', nargs='+', type=parse_setting, default=[], metavar='KEY=VALUE', dest='extra')
    return parser.parse_args(argv)


def main(argv=None):
    args = parse_args(argv)
    named = {'methods': args.methods, 'ship_name': args.ship, 'input_dir': args.input, 'output_dir': args.output,
             'target_ports': args.ports, 'target_routes': args.routes, 'run_name': args.run_name}
    overrides = {**dict(args.extra), **{k: v for k, v in named.items() if v is not None}}
    if args.no_plots:
        overrides.update(plot_routes=False, plot_comparison=False)
    try:
        run(make_config(**overrides), args.overwrite)
    except (ValueError, OSError, KeyError, ImportError, OutputConflict) as exc:
        print(f'ERROR: {exc}', file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
