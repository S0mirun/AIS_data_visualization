import unittest

import numpy as np

from synthetic import LAT0, LON0, M_PER_DEG, SHIP, Track, analyze, params, quay, to_latlon
from stop_classification import CoastIndex, axial_difference, cluster_stops

BERTH_X = -11.0


def berth(track, y=0.0, minutes=400):
    return track.go(-300, y, 5).go(-60, y, 2).go(BERTH_X, y, 0.8).stay(minutes, 1.0)


def types(events):
    return [e.stop_type for e in events]


class CaseTest(unittest.TestCase):
    def one(self, voyages):
        self.assertEqual(len(voyages), 1)
        return voyages[0]

    def test_anchorage_to_berth(self):
        t = Track(-12000, 2000).swing(400)
        depart = t.now
        t.go(-3000, 0, 9)
        berth(t)
        _, events, voyages = analyze(t)
        self.assertEqual(types(events), ['anchoring', 'berthed'])
        v = self.one(voyages)
        self.assertEqual(v.voyage_type, 'anchorage_arrival')
        self.assertAlmostEqual(v.departure, depart, delta=3)
        self.assertEqual(v.start, v.departure - 10)
        self.assertEqual(v.end, v.berthing + 20)
        self.assertEqual(v.berthing, events[1].start)
        self.assertFalse(v.truncated)

    def test_short_wait_does_not_split(self):
        t = Track(-12000, 2000).swing(400)
        depart = t.now
        t.go(-900, 0, 9).stay(30, 60)
        berth(t)
        _, events, voyages = analyze(t)
        self.assertEqual(types(events), ['anchoring', 'waiting', 'berthed'])
        v = self.one(voyages)
        self.assertEqual((v.voyage_type, v.waiting), ('anchorage_arrival', 1))
        self.assertAlmostEqual(v.start, depart - 10, delta=3)

    def test_long_wait_stays_in_voyage_as_undetermined(self):
        t = Track(-60000, 0).go(-900, 0, 11).stay(90, 60)
        berth(t)
        _, events, voyages = analyze(t)
        self.assertEqual(types(events), ['unknown', 'berthed'])
        v = self.one(voyages)
        self.assertEqual((v.voyage_type, v.unknown), ('undetermined', 1))
        self.assertEqual(v.start, v.berthing - 120)

    def test_harbour_wait_then_berth_like_akita(self):
        t = Track(-90000, 0, '2020-12-21 09:00').go(-1500, 0, 11).go(-250, 0, 5).stay(35, 60)
        wait_end = t.now
        berth(t, 400)
        tl, events, voyages = analyze(t)
        self.assertEqual(types(events), ['waiting', 'berthed'])
        v = self.one(voyages)
        self.assertEqual((v.voyage_type, v.waiting), ('direct_arrival', 1))
        self.assertGreater(v.berthing, wait_end)
        self.assertLess(v.start, events[0].start)

    def test_slow_manoeuvre_after_wait_is_not_merged(self):
        t = Track(-90000, 0, '2020-12-21 09:00').go(-1500, 0, 11).go(-330, 0, 5).stay(40, 60)
        t.go(-450, 150, .9).go(-160, 0, 1.2).go(BERTH_X, 0, .8).stay(700, 1)
        _, events, voyages = analyze(t)
        self.assertEqual(types(events), ['waiting', 'berthed'])
        self.assertEqual((self.one(voyages).voyage_type, voyages[0].waiting), ('direct_arrival', 1))

    def test_direct_arrival_across_midnight(self):
        t = Track(-90000, 0, '2026-01-10 19:30').go(-3000, 0, 11)
        berth(t)
        tl, _, voyages = analyze(t)
        v = self.one(voyages)
        self.assertEqual(v.voyage_type, 'direct_arrival')
        self.assertEqual((v.berthing - v.start, v.end - v.berthing), (120, 20))
        self.assertEqual((tl['TIME'][v.start].day, tl['TIME'][v.berthing].day), (10, 11))

    def test_anchorage_departure_outside_lookback(self):
        t = Track(-60000, 0).swing(300).go(-3000, 0, 9)
        berth(t)
        v = self.one(analyze(t)[2])
        self.assertEqual((v.voyage_type, v.berthing - v.start), ('direct_arrival', 120))

    def test_shift_between_berths(self):
        t = Track(-90000, 0).go(-3000, 0, 11)
        berth(t)
        depart = t.now
        t.go(-300, 100, 2).go(-300, 1200, 4)
        berth(t, 1200)
        _, _, voyages = analyze(t)
        self.assertEqual([v.voyage_type for v in voyages], ['direct_arrival', 'shift'])
        self.assertAlmostEqual(voyages[1].start, depart - 10, delta=3)

    def test_departure_from_other_port(self):
        t = Track(BERTH_X, 0).stay(300, 1).go(-14000, 0, 11).go(-3000, 2000, 11)
        berth(t, 2000)
        v = [v for v in analyze(t)[2] if v.start > 0][-1]
        self.assertEqual(v.voyage_type, 'port_to_port')

    def test_repositioning_is_one_berthing(self):
        t = Track(-90000, 0).go(-3000, 0, 11)
        berth(t, 0, 25)
        t.go(BERTH_X - 10, 20, .8).go(BERTH_X, 45, .8).stay(300, 1).go(BERTH_X, 85, .8).stay(300, 1)
        _, events, voyages = analyze(t)
        self.assertEqual(types(events), ['berthed'] * 3)
        self.assertEqual(self.one(voyages).berthing, events[0].start)

    def test_return_to_same_berth_is_new_voyage(self):
        t = Track(-90000, 0).go(-3000, 0, 11)
        berth(t)
        t.go(-50000, 0, 11).go(-3000, 0, 11)
        berth(t)
        self.assertEqual([v.voyage_type for v in analyze(t)[2]], ['direct_arrival'] * 2)


class QualityTest(unittest.TestCase):
    def approach(self):
        t = Track(-90000, 0).go(-3000, 0, 11)
        return berth(t)

    def test_position_spikes_and_speed_noise(self):
        t = self.approach()

        def edit(tl):
            i = t.now - 200
            for k in (i, i + 40, i + 90):
                tl['NORTH_LATITUDE_DECIMAL'][k] += 0.01
                tl['SHIP_SPEED_JUDGE'][k:k + 2] = 8.0
            tl['SHIP_SPEED_JUDGE'][i + 60] = 0.9
        _, events, voyages = analyze(t, edit=edit)
        self.assertEqual(types(events), ['berthed'])
        self.assertLess(events[0].displacement, 30)
        self.assertEqual(len(voyages), 1)

    def test_slow_drift_is_not_a_stop(self):
        t = Track(-30000, 0).go(-9000, 0, 9).go(-8000, 0, 0.4).go(-6500, 0, 1.0).go(-3000, 0, 9)
        berth(t)
        self.assertEqual(types(analyze(t)[1]), ['berthed'])

    def test_stop_go_is_not_filled(self):
        t = Track(-30000, 0).go(-9000, 0, 9)
        for k in range(8):
            t.stay(4, 90).go(-9000 + 400 * (k + 1), 0, 3)
        t.go(-3000, 0, 9)
        berth(t)
        self.assertEqual(types(analyze(t)[1]), ['berthed'])

    def test_held_data_is_not_a_stop(self):
        t = self.approach()

        def slow(tl):
            tl['SHIP_SPEED_JUDGE'][150:350] = np.where(tl['OBSERVED'][150:350], tl['SHIP_SPEED_JUDGE'][150:350], 0.0)
        _, events, voyages = analyze(t, off=[(150, 215)], edit=slow)
        self.assertEqual(types(events), ['berthed'])
        self.assertEqual(voyages[0].voyage_type, 'undetermined')
        self.assertEqual(voyages[0].start, 216)
        self.assertTrue(voyages[0].truncated)

    def test_short_gap_is_bridged_and_recorded(self):
        v = analyze(self.approach(), off=[(220, 235)])[2][0]
        self.assertEqual((v.voyage_type, v.missing_min, v.truncated), ('direct_arrival', 16, False))

    def test_data_ends_right_after_berthing(self):
        t = Track(-90000, 0).go(-3000, 0, 11)
        berth(t, 0, 6)
        _, events, voyages = analyze(t)
        self.assertEqual(types(events), ['unknown'])
        self.assertTrue(events[0].open_end)
        self.assertEqual((len(voyages), voyages[0].confirmed, voyages[0].truncated), (1, False, True))

    def test_long_gap_while_berthed_is_one_berthing(self):
        t = self.approach()
        a = t.now - 395
        _, events, voyages = analyze(t, off=[(a + 20, a + 200)])
        self.assertEqual(types(events), ['berthed', 'berthed'])
        self.assertEqual(len(voyages), 1)

    def test_missing_past(self):
        t = Track(-9000, 0).go(-3000, 0, 9)
        berth(t)
        v = analyze(t)[2][0]
        self.assertTrue(v.truncated)
        self.assertEqual(v.voyage_type, 'undetermined')
        self.assertIn('過去', v.note)

    def test_short_or_misaligned_or_unknown_heading(self):
        short = berth(Track(-90000, 0).go(-3000, 0, 11), 0, 40).go(-5000, 0, 9)
        self.assertEqual(types(analyze(short)[1]), ['unknown'])
        self.assertFalse(analyze(short)[2][0].confirmed)
        cross = Track(-90000, 0).go(-300, 0, 11).go(BERTH_X, 0, 2).stay(300, 60)
        self.assertEqual(types(analyze(cross)[1]), ['unknown'])

        def no_gyro(tl):
            tl['GYRO_VALID'][:] = False
        _, events, _ = analyze(self.approach(), edit=no_gyro)
        self.assertEqual(types(events), ['unknown'])

    def test_pier_not_in_terrain_is_kept_as_candidate(self):
        t = Track(-90000, 0).go(-800, 0, 11).stay(600, 1)
        _, events, voyages = analyze(t)
        self.assertEqual(types(events), ['unknown'])
        self.assertTrue(events[0].berth_possible)
        self.assertFalse(voyages[0].confirmed)

    def test_ambiguous_candidate_inside_voyage_is_not_repeated(self):
        t = Track(-90000, 0).go(-3000, 0, 11)
        berth(t, 1500, 30)
        t.go(-300, 1500, 3)
        berth(t, 0)
        _, events, voyages = analyze(t)
        self.assertEqual(types(events), ['unknown', 'berthed'])
        self.assertEqual([v.voyage_type for v in voyages], ['undetermined'])


class CoastTest(unittest.TestCase):
    def test_distance_and_direction(self):
        coast = CoastIndex(quay)
        lat, lon = to_latlon(-40.0, 30.0)
        d, point = coast.nearest(lat, lon)
        self.assertAlmostEqual(d, 40, places=2)
        angle, consistency = coast.direction(lat, lon, point, 50)
        self.assertAlmostEqual(axial_difference(angle, 0), 0, places=2)
        self.assertAlmostEqual(consistency, 1, places=5)

    def test_corner_is_undetermined_and_frame_is_ignored(self):
        def corner(a, b, c, d):
            lat, lon = to_latlon(np.array([0, 0, 500.0]), np.array([-500.0, 0, 0]))
            return [(lon, lat), (np.array([c, c]), np.array([a, b]))]
        coast = CoastIndex(corner)
        lat, lon = to_latlon(-10.0, 10.0)
        d, point = coast.nearest(lat, lon)
        self.assertLess(coast.direction(lat, lon, point, 50)[1], 0.1)
        i = round(LON0 / coast.STEP) * coast.STEP - 0.03
        self.assertGreater(coast.nearest(LAT0, i + 0.001)[0], 85)

    def test_far_offshore(self):
        coast = CoastIndex(quay)
        self.assertAlmostEqual(coast.nearest(*to_latlon(-10000.0, 0.0))[0], 10000, delta=30)
        self.assertTrue(np.isnan(coast.nearest(30.0, 130.0)[0]))

    def test_axial_difference(self):
        self.assertAlmostEqual(axial_difference(359, 2), 3)
        self.assertAlmostEqual(axial_difference(182, 1), 1)

    def test_clustering_is_optional(self):
        t = Track(-90000, 0).go(-3000, 0, 11)
        berth(t)
        _, events, _ = analyze(t)
        self.assertIsNone(events[0].cluster_id)
        cluster_stops(events * 3, params())
        self.assertEqual(events[0].cluster_id, 0)


if __name__ == '__main__':
    unittest.main()
