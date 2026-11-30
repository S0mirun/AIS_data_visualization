# DXT_custom

`Program/DXT.py` をデータ切り取り部分のみに整理し、船舶を選択できるようにしたもの（元の `Program/` は変更していない）。

## 実行
```
conda activate mypython2
cd DXT_custom
python DXT.py
```
- 対象船舶: `config.py` の `SHIP_NAME`（`ships.py` の `SHIPS` のキー）
- 船の諸元（Lpp, B, GPSアンテナ位置 X_gps / Y_gps など）: `ships.py`
- 出力モード・対象港: `DXT.py` 冒頭のスイッチと `focused_port`

## 入出力
| 種類 | 場所 |
|---|---|
| AISデータ | `raw_datas/captain/<ships.py の data_dir>/**/*.csv`（日ごと, shift-JIS, ファイル名に `YYYYmmdd` を含む） |
| 地図 | `raw_datas/terrain/`（C23 海岸線をポリゴン化した陸地データ。`polygon_metadata.csv` と各地域の csv。初回に `cache/terrain_polygons.npz` を作成。shapely 2.x が必要） |
| 出力 | `../output/<船名>/`（DXT_custom と同じ階層） `{cache, csv, traj, movie, overview, coordinates_of_port, SimulationSettings, postprocess}` |

## ファイル
| ファイル | 内容 |
|---|---|
| `DXT.py` | メイン（停泊点抽出 → 着桟等の区間切り出し → 出力） |
| `config.py` / `ships.py` | 対象船・パス / 船の諸元 |
| `input_data.py` | 生データ読み込み, 緯度経度変換, 船体中央位置 |
| `os_judge.py` | 操船状況(OS)の判定, 日をまたぐ連結 |
| `output.py` | csv / 航跡図 / 全体図 / 動画 |
| `terrain.py` | 陸地ポリゴンの読み込み・描画（塗りつぶし + 海岸線） |
| `ports.py` | 港・湾の範囲 |
| `analysis_utils.py` | 後処理用の関数（coord_conv を Python に移植した `caldistco` を含む） |
| `port_classify.py`, `guideline.py`, `veering.py`, `CheckWindAssumption.py`, `ElementalManeuvering.py`, `MultiPlot.py` | 後処理（DXT の出力を使用）。入出力先を `output/<船名>/` に変更済み |
