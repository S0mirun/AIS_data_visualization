import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import numpy as np
import pandas as pd

from synthetic import WOP_DIR, make_cfg, prepare, simulate, write_csv
import main
import visualization
from export_results import OutputConflict
from io_data import discover_routes

LEGS = [(10, 0.0, 9.0), (6, 12.0, 9.0), (10, 0.0, 9.0), (5, -14.0, 9.0), (12, 0.0, 9.0)]
METHODS = ['rot_threshold', 'curvature_threshold', 'hmm']


class PipelineTest(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.input, self.output = self.root / 'csv', self.root / 'out'
        for i in range(2):
            track = simulate(LEGS, heading0=5 + 20.0 * i, start=f'2026-01-1{i} 10:00:00')
            write_csv(track, self.input / 'PortA' / f'2026011{i}_1000_PortA_beathing.csv')

    def cfg(self, **overrides):
        return make_cfg(**{'input_dir': str(self.input), 'output_dir': str(self.output), **overrides})

    def read(self, *parts):
        return pd.read_csv(self.output.joinpath(*parts), encoding='utf-8-sig')

    def test_all_methods_outputs_and_ids(self):
        main.run(self.cfg())
        base = self.read('preprocessed_points.csv').set_index(['route_id', 'point_index'])
        for method in METHODS:
            points = self.read(method, 'classified_points.csv')
            segments = self.read(method, 'classified_segments.csv').set_index('segment_id')
            candidates = self.read(method, 'wop_pop.csv')
            self.assertEqual(len(candidates), 8)
            indexed = points.set_index(['route_id', 'point_index'])
            for row in candidates.itertuples():
                point = indexed.loc[(row.route_id, row.point_index)]
                self.assertEqual(point['segment_id'], row.segment_id)
                self.assertEqual(point['source_row'], base.loc[(row.route_id, row.point_index), 'source_row'])
                edge = 'start_index' if row.candidate_type == 'WOP_candidate' else 'end_index'
                self.assertEqual(segments.loc[row.segment_id, edge], row.point_index)
            self.assertEqual(len(list((self.output / method / 'routes').glob('*.png'))), 2)
        for name in ('training_scores', 'state_means', 'transition_matrix', 'state_probabilities'):
            self.assertTrue((self.output / 'hmm' / f'{name}.csv').exists())
        self.assertEqual(len(list((self.output / 'comparison' / 'routes').glob('*.png'))), 2)
        self.assertEqual(self.read('method_summary.csv')['method'].tolist(), METHODS)

    def test_single_method_then_other_keeps_summary(self):
        options = {'plot_routes': False}
        main.run(self.cfg(methods=['rot_threshold'], **options))
        self.assertFalse((self.output / 'comparison').exists())
        main.run(self.cfg(methods=['curvature_threshold'], **options))
        self.assertEqual(self.read('method_summary.csv')['method'].tolist(), METHODS[:2])

    def test_different_settings_are_not_overwritten(self):
        options = {'methods': ['rot_threshold'], 'plot_routes': False}
        main.run(self.cfg(**options))
        with self.assertRaises(OutputConflict):
            main.run(self.cfg(rot_threshold_deg_min=3.0, **options))
        main.run(self.cfg(rot_threshold_deg_min=3.0, run_name='rot3', **options))
        self.assertTrue((self.output / 'rot3' / 'config.json').exists())
        main.run(self.cfg(rot_threshold_deg_min=3.0, **options), overwrite=True)

    def test_duplicates_and_name_collisions(self):
        track = simulate(LEGS, start='2026-01-10 10:00:00')
        write_csv(track, self.input / 'PortA_sub' / '20260110_1000_PortA_sub_beathing.csv')
        write_csv(simulate(LEGS, heading0=99), self.input / 'PortB' / '20260110_1000_PortA_beathing.csv')
        write_csv(track, self.input / 'PortA' / '20260110_1000_PortA_unbeathing_x.csv')
        _, routes = discover_routes(self.cfg())
        self.assertEqual(len(routes), 3)
        self.assertEqual(sum(len(r.duplicates) for r in routes), 1)
        self.assertEqual(len({r.route_id for r in routes}), 3)
        _, routes = discover_routes(self.cfg(target_ports=['PortB']))
        self.assertEqual([r.path.parent.name for r in routes], ['PortB'])

    def test_missing_input_guides_to_dxt(self):
        with self.assertRaisesRegex(FileNotFoundError, 'DXT.py'):
            main.run(self.cfg(input_pattern='nothing.csv'))

    def test_hmmlearn_not_required_for_thresholds(self):
        code = ('import sys; sys.modules["hmmlearn"] = None; sys.path.insert(0, sys.argv[1]); import main; '
                'sys.exit(main.main(["--methods", "rot_threshold", "--no-plots", "--ship", "Shin-kyowamaru", '
                '"--input", sys.argv[2], "--output", sys.argv[3]]))')
        done = subprocess.run([sys.executable, '-B', '-c', code, str(WOP_DIR), str(self.input), str(self.output)],
                              capture_output=True, text=True)
        self.assertEqual(done.returncode, 0, done.stderr)


class TerrainTest(unittest.TestCase):
    def test_terrain_uses_track_transform_and_keeps_holes(self):
        route, cfg = prepare(simulate(LEGS, heading0=30.0), plot_terrain=True)
        p = route.points
        lon, lat = p['lon'].to_numpy(), p['lat'].to_numpy()
        ring = lambda r: (133.7 + r * np.array([0, 1, 1, 0, 0]), 34.5 + r * np.array([0, 0, 1, 1, 0]))
        import plot_terrain
        with mock.patch.object(plot_terrain, 'iter_polygons', return_value=[[ring(.02), ring(.01)]]) as polygons, \
                mock.patch.object(plot_terrain, 'iter_curves', return_value=[(lon, lat)]):
            for frame in ('berth', 'north'):
                cfg['map_frame'] = frame
                u, v = visualization.map_xy(route, cfg)
                limits = visualization.map_limits(u, v, 311, 1)
                land, coast = visualization.terrain_shapes(route.frame, limits, cfg)
                np.testing.assert_allclose(coast[0], np.column_stack([u, v]), atol=1e-6)
                self.assertEqual((land[0].codes == 1).sum(), 2)
                south, north, west, east = polygons.call_args.args
                self.assertTrue(south < lat.min() and north > lat.max() and west < lon.min() and east > lon.max())


if __name__ == '__main__':
    unittest.main()
