import unittest
from unittest import mock

import numpy as np
import pandas as pd

from synthetic import prepare, simulate
import segmentation
from segmentation import KEEP, OUTSIDE, TURN, UNKNOWN, run_method


def analyse(track, method='rot_threshold', **overrides):
    route, cfg = prepare(track, **overrides)
    return run_method(route.points, method, cfg), cfg


def turns(result):
    return result.segments[result.segments['label'] == TURN].reset_index(drop=True)


class ThresholdTest(unittest.TestCase):
    def test_straight_has_no_turn(self):
        track = simulate([(25, 0.0, 9.0)])
        for method in ('rot_threshold', 'curvature_threshold'):
            result, _ = analyse(track, method)
            self.assertEqual(len(turns(result)), 0)
            self.assertEqual(len(result.candidates), 0)

    def test_known_turn_boundaries(self):
        for rate, side in ((12.0, 'right'), (-12.0, 'left')):
            track = simulate([(10, 0.0, 9.0), (6, rate, 9.0), (14, 0.0, 9.0)], heading0=355.0)
            for method in ('rot_threshold', 'curvature_threshold'):
                result, _ = analyse(track, method)
                t = turns(result)
                self.assertEqual(len(t), 1)
                self.assertEqual((t['start_index'][0], t['end_index'][0]), (10, 16))
                self.assertEqual(t['turn_direction'][0], side)
                self.assertAlmostEqual(t['net_heading_change_deg'][0], rate * 6, places=3)
                self.assertTrue(t['complete'][0])
                c = result.candidates.set_index('candidate_type')
                self.assertEqual(c.loc['WOP_candidate', 'adjacent_point_index'], 9)
                self.assertEqual(c.loc['POP_candidate', 'adjacent_point_index'], 17)
                self.assertEqual(c.loc['POP_candidate', 'boundary_interval_s'], 60)

    def test_turn_at_start_is_censored(self):
        result, _ = analyse(simulate([(6, 12.0, 9.0), (18, 0.0, 9.0)]))
        t = turns(result)
        self.assertFalse(t['wop_confirmed'][0])
        self.assertEqual(t['wop_censor_reason'][0], 'route_start')
        self.assertEqual(result.candidates['candidate_type'].tolist(), ['POP_candidate'])
        self.assertFalse(result.candidates['segment_complete'].iloc[0])

    def test_turn_across_cutoff_is_censored(self):
        result, _ = analyse(simulate([(15, 0.0, 9.0), (8, 10.0, 6.0)], approach=False))
        t = turns(result)
        self.assertEqual(t['pop_censor_reason'].iloc[-1], 'cutoff')
        self.assertEqual(result.candidates['candidate_type'].tolist(), ['WOP_candidate'])
        self.assertTrue((result.points.loc[~result.points['included'], 'label'] == OUTSIDE).all())

    def test_gap_and_unknown_are_censored_and_never_merged(self):
        track = simulate([(10, 0.0, 9.0), (9, 12.0, 9.0), (14, 0.0, 9.0)])
        gap = track.drop(index=range(13, 17)).reset_index(drop=True)
        result, _ = analyse(gap, merge_gap_s=3600)
        t = turns(result)
        self.assertEqual(len(t), 2)
        self.assertEqual((t['pop_censor_reason'][0], t['wop_censor_reason'][1]), ('data_gap', 'data_gap'))
        zero = track.copy()
        zero.loc[14, 'heading'] = 0.0
        result, _ = analyse(zero, merge_gap_s=3600)
        t = turns(result)
        self.assertEqual(len(t), 2)
        self.assertEqual((t['pop_censor_reason'][0], t['wop_censor_reason'][1]), ('unknown', 'unknown'))
        self.assertEqual(result.points['label'].iloc[14], UNKNOWN)

    def test_single_point_turn_is_uncertain(self):
        result, _ = analyse(simulate([(10, 0.0, 9.0), (1, 9.0, 9.0), (18, 0.0, 9.0)]), rot_threshold_deg_min=4.4)
        single, _ = analyse(simulate([(10.5, 0.0, 9.0), (1, 9.0, 9.0), (17.5, 0.0, 9.0)]), rot_threshold_deg_min=3.0)
        self.assertEqual(turns(result)['n_points'][0], 2)
        self.assertTrue(turns(single)['single_point'][0])
        self.assertTrue(single.candidates['boundary_uncertain'].all())

    def test_hysteresis(self):
        track = simulate([(10, 0.0, 9.0), (4, 12.0, 9.0), (4, 3.0, 9.0), (12, 0.0, 9.0)])
        plain, _ = analyse(track, rot_threshold_deg_min=5.0)
        wide, _ = analyse(track, rot_threshold_deg_min=5.0, rot_threshold_end_deg_min=2.0, hysteresis=True)
        self.assertGreater(turns(wide)['n_points'][0], turns(plain)['n_points'][0])


class PostprocessTest(unittest.TestCase):
    def two_turns(self, second):
        return simulate([(8, 0.0, 9.0), (4, 12.0, 9.0), (4, 0.0, 9.0), (4, second, 9.0), (12, 0.0, 9.0)])

    def test_merge_same_direction_only(self):
        same, _ = analyse(self.two_turns(12.0), merge_gap_s=300)
        opposite, _ = analyse(self.two_turns(-12.0), merge_gap_s=300)
        off, _ = analyse(self.two_turns(12.0))
        self.assertEqual([len(turns(r)) for r in (same, opposite, off)], [1, 2, 2])
        self.assertEqual(same.log['action'].tolist(), ['merged_gap'])
        self.assertEqual((same.points['label_raw'] == KEEP).sum() - (same.points['label'] == KEEP).sum(), 3)

    def test_small_turn_removed_and_logged(self):
        track = simulate([(8, 0.0, 9.0), (1, 4.0, 9.0), (8, 0.0, 9.0), (5, 12.0, 9.0), (12, 0.0, 9.0)])
        result, _ = analyse(track, min_net_heading_change_deg=5, rot_threshold_deg_min=1.9)
        self.assertEqual(len(turns(result)), 1)
        self.assertEqual(result.log['action'].tolist(), ['removed_small_net_change'])

    def test_censored_turn_is_not_removed(self):
        result, _ = analyse(simulate([(2, 6.0, 9.0), (24, 0.0, 9.0)]), min_turn_duration_s=600)
        self.assertEqual(len(turns(result)), 1)
        self.assertEqual(result.log['action'].tolist(), ['kept_censored_short_duration'])


class HmmTest(unittest.TestCase):
    def points(self, n=3, legs=None):
        frames = []
        rng = np.random.default_rng(0)
        for i in range(n):
            track = simulate(legs or [(12, 0.0, 9.0), (6 + i, 14.0, 9.0), (10, 0.0, 9.0), (5, -11.0, 9.0), (14, 0.0, 9.0)])
            track['heading'] = (track['heading'] + rng.normal(0, .15, len(track))) % 360
            route, cfg = prepare(track, name=f'route{i}')
            frames.append(route.points)
        return pd.concat(frames, ignore_index=True), cfg

    def test_labels_and_sequence_lengths(self):
        points, cfg = self.points()
        with mock.patch.object(segmentation, 'fit_hmm', wraps=segmentation.fit_hmm) as fit:
            result = run_method(points, 'hmm', cfg)
        z, lengths, _ = fit.call_args.args
        self.assertEqual(len(lengths), 3)
        self.assertEqual(sum(lengths), len(z))
        self.assertEqual(lengths, points[points['classifiable']].groupby('route_id', sort=False).size().tolist())
        self.assertEqual(result.status, 'ok')
        mean = result.points.groupby('label')['abs_rot_deg_min'].mean()
        self.assertGreater(mean[TURN], mean[KEEP])
        self.assertEqual(len(turns(result)), 6)
        means = result.extras['state_means'].set_index('label')['mean_abs_rot_deg_min']
        self.assertGreater(means[TURN], means[KEEP])
        probability = result.extras['state_probabilities']
        np.testing.assert_allclose(probability[['p_course_keeping', 'p_course_alteration']].sum(axis=1), 1)

    def test_reproducible(self):
        points, cfg = self.points()
        a, b = (run_method(points, 'hmm', cfg) for _ in range(2))
        pd.testing.assert_frame_equal(a.segments, b.segments)

    def test_identical_states_are_rejected(self):
        points, cfg = self.points(legs=[(30, 0.0, 9.0)])
        result = run_method(points, 'hmm', cfg)
        self.assertEqual(result.status, 'failed')
        self.assertTrue(result.message)
        self.assertFalse(result.points['label'].isin([KEEP, TURN]).any())

    def test_non_convergence_is_reported(self):
        points, cfg = self.points()
        result = run_method(points, 'hmm', {**cfg, 'hmm_n_iter': 1})
        self.assertEqual(result.status, 'failed')
        self.assertIn('収束', result.message)
        self.assertEqual(set(result.points.loc[result.points['classifiable'], 'unknown_reason']), {'hmm_not_fitted'})


if __name__ == '__main__':
    unittest.main()
