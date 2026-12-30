import unittest

import numpy as np

from synthetic import make_cfg, prepare, simulate, time_index
from preprocessing import (LocalFrame, RouteExcluded, find_cutoff, flag_gyro_zero, run_features)
from visualization import map_xy


class FeatureTest(unittest.TestCase):
    def test_straight_line_across_north(self):
        track = simulate([(20, 0.0, 9.0)], heading0=0.0)
        track['heading'] = np.where(np.arange(len(track)) % 2, 359.6, 0.4)
        route, _ = prepare(track)
        used = route.points[route.points['classifiable']]
        self.assertLess(used['abs_rot_deg_min'].max(), 1.0)
        self.assertLess(used['abs_curvature_1_m'].max(), 1e-5)

    def test_turn_sign_and_curvature(self):
        for rate in (12.0, -12.0):
            track = simulate([(8, 0.0, 9.0), (8, rate, 9.0), (10, 0.0, 9.0)], heading0=350.0)
            route, _ = prepare(track)
            p = route.points.iloc[10:15]
            np.testing.assert_allclose(p['rot_deg_min'], rate, atol=0.05)
            expected = np.deg2rad(rate / 60) / (9.0 * 1852 / 3600)
            np.testing.assert_allclose(p['curvature_1_m'], expected, rtol=0.03)
            self.assertLess(route.points['abs_rot_deg_min'].max(), 13)

    def test_irregular_sampling_derivative(self):
        t = np.cumsum(np.r_[0, np.tile([1.0, 7.0, 3.0, 20.0], 10)])
        f = run_features(t, 5 * t, np.zeros_like(t), 0.05 * t, make_cfg())
        np.testing.assert_allclose(f['rot_deg_min'], 3.0)
        np.testing.assert_allclose(f['curvature_1_m'][np.isfinite(f['curvature_1_m'])], 0, atol=1e-12)

    def test_high_frequency_input(self):
        track = simulate([(5, 0.0, 9.0), (5, 12.0, 9.0), (8, 0.0, 9.0)], dt=10)
        route, _ = prepare(track, max_gap_s=30)
        self.assertEqual(route.report['sampling_median_s'], 10)
        np.testing.assert_allclose(route.points['rot_deg_min'].iloc[35:55], 12.0, atol=0.1)

    def test_smoothing_ignores_points_beyond_cutoff(self):
        track = simulate([(20, 0.0, 9.0)])
        changed = track.copy()
        options = {'smoothing_method': 'local_polynomial', 'smoothing_window_s': 400}
        first, _ = prepare(track, **options)
        inside = first.points.index[~first.points['included']][:-12]
        changed.loc[inside, 'heading'] = 77.0
        second, _ = prepare(changed, **options)
        keep = first.points['included']
        np.testing.assert_array_equal(first.points.loc[keep, 'rot_deg_min'], second.points.loc[keep, 'rot_deg_min'])


class CutoffTest(unittest.TestCase):
    def cut(self, x, y, limit=300, mode='first_entry', t=None, gap=180):
        x, y = np.asarray(x, float), np.asarray(y, float)
        t = np.arange(len(x)) * 60.0 if t is None else np.asarray(t, float)
        return find_cutoff(t, x, y, np.ones(len(x), bool), 0.0, 0.0, limit, mode, gap)

    def test_straight_distance_not_path_length(self):
        a = np.linspace(0, np.pi, 30)
        x, y = np.r_[1000 * np.cos(a), -600, -200, 0], np.r_[1000 * np.sin(a), 0, 0, 0]
        _, included, info = self.cut(x, y)
        self.assertEqual(included.sum(), 31)
        self.assertAlmostEqual(info['cutoff_x_m'], -300)
        self.assertAlmostEqual(info['cutoff_elapsed_s'], 30 * 60 + 0.75 * 60)

    def test_point_on_boundary_is_included(self):
        _, included, _ = self.cut([600, 300, 0], [0, 0, 0])
        self.assertEqual(included.tolist(), [True, True, False])

    def test_reentry(self):
        x = [900, 500, 200, 500, 700, 100, 0]
        _, first, info = self.cut(x, [0] * 7)
        _, last, _ = self.cut(x, [0] * 7, mode='last_entry')
        self.assertEqual(info['reentry_count'], 1)
        self.assertEqual(first.tolist(), [True, True] + [False] * 5)
        self.assertEqual(last.tolist(), [True, True, False, True, True, False, False])

    def test_failures_and_uncertain_boundary(self):
        self.assertEqual(self.cut([100, 0], [0, 0])[2]['cutoff_error'], 'starts_inside_cutoff')
        self.assertEqual(self.cut([900, 800], [0, 0])[2]['cutoff_error'], 'never_reaches_cutoff')
        info = self.cut([900, 100], [0, 0], t=[0, 600])[2]
        self.assertTrue(info['cutoff_uncertain'])
        self.assertNotIn('cutoff_x_m', info)

    def test_turn_just_before_berth_is_out_of_range(self):
        track = simulate([(20, 0.0, 9.0), (3, 0.0, 3.0), (3, 30.0, 1.0)], approach=False)
        route, _ = prepare(track)
        p = route.points
        self.assertGreater(p['abs_rot_deg_min'].max(), 20)
        self.assertLess(p.loc[p['included'], 'abs_rot_deg_min'].max(), 1e-6)
        self.assertGreater(p.loc[p['included'], 'distance_L'].min(), 3)


class QualityTest(unittest.TestCase):
    def test_gyro_zero(self):
        flag = flag_gyro_zero([90, 91, 0, 0, 92, 93], 10)
        self.assertEqual(flag.tolist(), [False, False, True, True, False, False])
        self.assertFalse(flag_gyro_zero([345, 0, 15], 10).any())
        self.assertFalse(flag_gyro_zero([358, 0, 0, 2], 10).any())
        self.assertTrue(flag_gyro_zero([0, 0, 0], 10).all())

    def test_missing_gyro_does_not_create_turn(self):
        track = simulate([(25, 0.0, 9.0)], heading0=90.0)
        track.loc[10, 'heading'] = 0.0
        route, _ = prepare(track)
        self.assertEqual(route.points['unknown_reason'].iloc[10], 'gyro_zero_suspected')
        self.assertLess(route.points['abs_rot_deg_min'].max(), 1e-6)

    def test_hold_is_unknown_and_splits_runs(self):
        track = simulate([(25, 0.0, 9.0)], heading0=90.0)
        track.loc[10:13, ['lat', 'lon', 'heading', 'speed']] = track.loc[9, ['lat', 'lon', 'heading', 'speed']].values
        route, _ = prepare(track)
        p = route.points
        self.assertEqual(p['unknown_reason'].iloc[10:14].tolist(), ['hold_suspected'] * 4)
        self.assertNotEqual(p['run_id'].iloc[9], p['run_id'].iloc[14])
        self.assertEqual(route.report['hold_suspected_rows'], 4)
        self.assertEqual(route.report['berth_method'], 'tail_mean')

    def test_bad_rows(self):
        track = simulate([(25, 0.0, 9.0)], heading0=90.0).astype({'lat': object})
        track.loc[5, 'lat'] = '**°**.****’*'
        track.loc[8, 'lat'] = 10.0
        track = track.iloc[[0, 1, 2, 3, 4, 4, *range(5, len(track))]].reset_index(drop=True)
        track = track.iloc[::-1].reset_index(drop=True)
        route, _ = prepare(track)
        p = route.points
        self.assertTrue(p['timestamp'].is_monotonic_increasing)
        self.assertEqual(route.report['duplicate_timestamp_rows'], 1)
        self.assertEqual(p['unknown_reason'].iloc[5], 'invalid_position')
        self.assertEqual(p['unknown_reason'].iloc[8], 'position_outlier')
        self.assertLess(p['abs_curvature_1_m'].max(), 1e-5)

    def test_outlier_beyond_cutoff_is_not_drawn(self):
        track = simulate([(25, 0.0, 9.0)])
        track.loc[len(track) - 5, 'lat'] = 10.0
        route, cfg = prepare(track)
        row = route.points.iloc[-5]
        self.assertEqual((row['unknown_reason'], row['position_ok']), ('beyond_cutoff', False))
        self.assertTrue(np.isnan(map_xy(route, cfg)[0][-5]))

    def test_long_gap_splits_runs(self):
        track = simulate([(12, 0.0, 9.0), (6, 15.0, 9.0), (12, 0.0, 9.0)])
        track = track.drop(index=range(12, 18)).reset_index(drop=True)
        route, _ = prepare(track)
        p = route.points
        self.assertNotEqual(p['run_id'].iloc[11], p['run_id'].iloc[12])
        self.assertLess(p['abs_rot_deg_min'].max(), 1e-6)

    def test_low_speed_is_unknown(self):
        track = simulate([(12, 0.0, 9.0), (6, 5.0, 0.2), (15, 0.0, 9.0)])
        route, _ = prepare(track)
        self.assertEqual(set(route.points['unknown_reason'].iloc[13:17]), {'low_speed'})

    def test_zero_gps_speed_uses_position(self):
        track = simulate([(25, 0.0, 9.0)])
        track['speed'] = 0.0
        route, _ = prepare(track)
        self.assertEqual(route.report['speed_source'], 'POSITION')
        self.assertAlmostEqual(route.points['speed_kt'].iloc[8], 9.0, delta=0.1)

    def test_no_berth_tail(self):
        track = simulate([(25, 0.0, 9.0)], stop_min=0, approach=False)
        with self.assertRaises(RouteExcluded) as caught:
            prepare(track)
        self.assertEqual(caught.exception.reason, 'no_stable_berth_tail')
        route, _ = prepare(track, berth_fallback='last_point')
        self.assertEqual(route.report['berth_method'], 'last_point_fallback')

    def test_midship_correction(self):
        track = simulate([(25, 0.0, 9.0)], heading0=5.0)
        gps, _ = prepare(track)
        mid, _ = prepare(track, position_reference='midship')
        i = time_index(track, 5)
        shift = (mid.points['lat'] - gps.points['lat']).iloc[i] * 40000e3 / 360
        psi = np.deg2rad(5.0)
        self.assertAlmostEqual(shift, (103.8 / 2 - 24.0) * np.cos(psi) + (14.0 - 16.0 / 2) * np.sin(psi), places=3)


class FrameTest(unittest.TestCase):
    def test_round_trip_and_rotation(self):
        frame = LocalFrame(34.5, 133.7, 120.0, -50.0, 90.0)
        x, y = np.array([10.0, 500.0]), np.array([3.0, -800.0])
        np.testing.assert_allclose(frame.from_map(*frame.to_map(x, y)), [x, y], atol=1e-9)
        u, v = frame.to_map(220.0, -50.0)
        np.testing.assert_allclose([u, v], [0, 100], atol=1e-9)


if __name__ == '__main__':
    unittest.main()
