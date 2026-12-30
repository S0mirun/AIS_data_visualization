import os
import re
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import numpy as np
import pandas as pd

from synthetic import SHIP, Track, quay
import config
import input_data
import terrain
from ships import ShipStatus
from timeline import BUILD_TIMELINE, SLICE


def write_raw(tl, folder, drop=(), speed=None):
    keep = tl['OBSERVED'].copy()
    for a, b in drop:
        keep[a:b + 1] = False
    n = len(tl['TIME'])
    for first in range(0, n, 1440):
        ix = np.arange(first, first + 1440)
        ix = ix[keep[ix]]
        if len(ix) == 0:
            continue
        T = tl['TIME'][ix]
        gps = tl['SHIP_SPEED_GPS'][ix] if speed is None else np.full(len(ix), speed)
        pd.DataFrame({
            '日付': T.strftime('%Y/%m/%d'), '時刻': T.strftime('%H:%M:%S'),
            '緯度': [input_data.CONVERT_LATLONG_FROM_D_TO_DM(v, 'latitude') for v in tl['NORTH_LATITUDE_DECIMAL'][ix]],
            '経度': [input_data.CONVERT_LATLONG_FROM_D_TO_DM(v, 'longitude') for v in tl['EAST_LONGITUDE_DECIMAL'][ix]],
            'GPS方位': tl['HEAD_ANGLE_GPS'][ix].round(1), 'ジャイロ方位': tl['HEAD_ANGLE_GYRO'][ix].round(1),
            'GPS船速': gps.round(1), 'ログ船速': tl['SHIP_SPEED_LOG'][ix].round(1), '風向': 0.0, '風速': 1.0,
        }).to_csv(Path(folder) / f'S{T[0]:%Y%m%d}.csv', index=False, encoding='cp932')


def voyage_track():
    t = Track(-90000, 0, '2026-01-10 19:30').go(-1500, 0, 11).go(-300, 0, 5).stay(25, 60)
    return t.go(-60, 0, 2).go(-11, 0, .8).stay(500, 1)


class InputTest(unittest.TestCase):
    def load(self, drop, ship=SHIP, speed=None):
        with tempfile.TemporaryDirectory() as folder:
            tl = voyage_track().timeline()
            write_raw(tl, folder, drop, speed)
            files, index = input_data.list_data_files(folder)
            dates = [pd.Timestamp(d).date() for d in index]
            return tl, BUILD_TIMELINE(files, dates, lambda f: input_data.INPUT_DATA(
                f, ship.Lpp, ship.B, ship.X_gps, ship.Y_gps, ship.speed_source))

    def test_second_gap_holds_the_previous_value(self):
        _, tl = self.load([(1200, 1209), (1300, 1304)])
        lon = tl['EAST_LONGITUDE_DECIMAL']
        self.assertTrue((lon[1300:1305] == lon[1299]).all())
        self.assertFalse(tl['OBSERVED'][1300:1305].any())
        self.assertTrue(tl['OBSERVED'][1305])

    def test_padded_last_minute_is_not_observed(self):
        _, tl = self.load([(1400, 1439)])
        self.assertFalse(tl['OBSERVED'][1400:1440].any())
        self.assertTrue(tl['OBSERVED'][1440])
        self.assertEqual(len(SLICE(tl, 1380, 1500)['AIS_OFF_START']), 1)

    def test_missing_day_is_not_observed(self):
        with tempfile.TemporaryDirectory() as folder:
            source = Track(-90000, 0).go(-300, 0, 11).stay(3500, 1).timeline()
            write_raw(source, folder, [(1440, 2879)])
            files, index = input_data.list_data_files(folder)
            tl = BUILD_TIMELINE(files, [pd.Timestamp(d).date() for d in index], lambda f: input_data.INPUT_DATA(
                f, SHIP.Lpp, SHIP.B, SHIP.X_gps, SHIP.Y_gps))
        self.assertFalse(tl['OBSERVED'][1440:2880].any())
        self.assertTrue(tl['OBSERVED'][2880:2900].all())


class PipelineTest(unittest.TestCase):
    def run_dxt(self, folder, ship=SHIP, speed=None):
        root = Path(folder)
        (root / 'raw').mkdir()
        write_raw(voyage_track().timeline(), root / 'raw', speed=speed)
        out = root / 'out'
        names = {'CACHE_DIR': 'cache', 'CSV_DIR': 'csv', 'AMBIGUOUS_DIR': 'csv_ambiguous', 'STOP_MAP_DIR': 'stop_map',
                 'TRAJ_DIR': 'traj', 'MOVIE_DIR': 'movie', 'OVERVIEW_DIR': 'overview'}
        values = {**{k: str(out / v) for k, v in names.items()}, 'OUT_DIR': str(out), 'DATA_DIR': str(root / 'raw'),
                  'ship_status': ship}
        os.makedirs(out)
        for name in ('DXT', 'output', 'stop_plot'):
            sys.modules.pop(name, None)
        with mock.patch.multiple(config, **values), mock.patch.object(terrain, 'iter_curves', quay), \
                mock.patch.object(terrain, 'plot_terrain'):
            import DXT
            DXT.CSV_SW, DXT.TRAJ_SW, DXT.OVERVIEW_SW, DXT.focused_port = 0, 0, 1, [DXT.overall, DXT.Akita_bay, DXT.Akita_bay.port1]
            DXT.main()
            DXT.ALL_FILE_READ = 1
            with mock.patch.object(DXT, 'BUILD_TIMELINE', side_effect=AssertionError):
                DXT.main()
        return out

    def check(self, out):
        voyages = pd.read_csv(out / 'voyage_events.csv')
        self.assertEqual(voyages['voyage_type'].tolist(), ['direct_arrival'])
        self.assertEqual(voyages['port_name'].tolist(), ['Akita_port1'])
        self.assertEqual(voyages['waiting_event_count'].tolist(), [1])
        files = voyages['output_filename'][0].split(';')
        self.assertEqual(len(files), 3)
        for f in files:
            self.assertRegex(Path(f).name, r'^\d{8}_\d{4}_\w+_beathing\.csv$')
        return out / files[0]

    def test_outputs_and_postprocess_contract(self):
        with tempfile.TemporaryDirectory() as folder:
            out = self.run_dxt(folder)
            path = self.check(out)
            table = pd.read_csv(path, encoding='cp932')
            self.assertEqual(table.columns.tolist(), ['日付', '時刻', '緯度', '経度', 'GPS方位', 'ジャイロ方位', 'GPS船速',
                                                      'ログ船速', '風向', '風速'])
            self.assertEqual(len(table), 141)
            stamp = pd.to_datetime(re.match(r'\d{8}_\d{4}', path.name).group(), format='%Y%m%d_%H%M')
            again = input_data.INPUT_DATA2(str(path), SHIP.Lpp, SHIP.B, SHIP.X_gps, SHIP.Y_gps)
            self.assertEqual(list(again['TIME']).index(stamp), 120)
            rest = input_data.pickle_load(str(out / 'cache' / 'df_rest_all.pickle'))
            self.assertEqual(rest.columns[:5].tolist(), ['date', 'Latitude', 'Longitude', 'time[min]', 'Psi[rad]'])
            self.assertIn(stamp, list(rest.iloc[:, 0]))
            self.assertEqual(len(list((out / 'traj').glob('*.png'))), 2)
            self.assertEqual(len(list((out / 'stop_map').glob('*.png'))), 3)

    def test_position_speed_source(self):
        ship = ShipStatus('POS', {'data_dir': '', 'L': 103.8, 'B': 16.0, 'X_gps': 8.0, 'Y_gps': 51.9, 'speed_source': 'POSITION'})
        with tempfile.TemporaryDirectory() as folder:
            self.check(self.run_dxt(folder, ship, speed=0.0))


if __name__ == '__main__':
    unittest.main()
