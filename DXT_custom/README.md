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

## 操船状況（OS）の判定と `target_OS`
`os_judge.py` の `INFO_AROUND_OS` が 1 分ごとの船速（`ships.py` の `speed_source` で選択）から判定する。
パラメータは `DXT.py` の `min_speed`（0.5 kt）, `max_speed`（10 kt）, `interval`（10 分）。

1. 速度で仮分類: `min_speed` 未満 → **2: rest**、`max_speed` 以上 → **1: run**、その間 → **0: unknown**
2. `interval` 未満しか続かない run / rest は 0 に戻す
3. 0 の区間を前後の状態で分類する

| 番号 | 名前 | 前 → 後 | 意味 |
|---|---|---|---|
| 0 | unknown | — | 判定不能（ファイル先頭・末尾など前後が決まらない区間） |
| 1 | run | — | 航行（`max_speed` 以上） |
| 2 | rest | — | 停泊（`min_speed` 未満） |
| 3 | beathing（berthing） | run → rest | 減速して停泊＝入港・着岸 |
| 4 | unbeathing（unberthing） | rest → run | 停泊から加速＝離岸・出港 |
| 5 | lowspeed1 | run → run | 航行中に `interval` を超える低速（狭水道・待機など）。`interval` 以下なら run |
| 6 | lowspeed2 | rest → rest | 停泊 → 低速移動 → 停泊＝港内移動（シフト）など。`interval` 以下なら rest |

- 日をまたぐ区間は `JUDGE_OS` が同じ規則で判定する。
- `DXT.py` の `target_OS`（既定 `[3, 6]`）に含まれる OS の区間を切り出す。切り出し範囲は区間の開始から、次の OS に変わってから `margin`（20 分）後まで（次の変化・データ末尾が先ならそこまで）。
- 切り出した区間は csv / movie として `日付_時刻_港名_操船状況` の名前で出力される（例: `..._beathing.csv`）。
- 名前の綴り（`beathing` / `unbeathing`）はコード上の表記のまま。
