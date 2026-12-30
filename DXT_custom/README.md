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
| 出力 | `../output/<船名>/stop_event/`（DXT_custom と同じ階層） `{cache, csv, csv_ambiguous, stop_map, traj, movie, overview, coordinates_of_port, SimulationSettings, postprocess}`, `stop_events.csv`, `voyage_events.csv` |

旧方式（船速のみの判定）の出力は `../output/<船名>/` 直下に残り、上書きされない。

## ファイル
| ファイル | 内容 |
|---|---|
| `DXT.py` | メイン（読み込み → 停止の検出・分類 → 着桟経路の決定 → 出力） |
| `config.py` / `ships.py` | 対象船・パス・判定の閾値 / 船の諸元 |
| `input_data.py` | 生データ読み込み, 緯度経度変換, 船体中央位置 |
| `timeline.py` | 日ごとの1分値を1本の時系列に連結（欠けた日は欠測として埋める） |
| `stop_detection.py` | 停止イベントの検出 |
| `stop_classification.py` | 海岸線との距離・方向の計算, 着桟・錨泊・待機の分類, クラスタリング |
| `voyage_extraction.py` | csv の切り出し範囲の決定, 一覧表の作成 |
| `os_judge.py` | 1分ごとの運動状態（航跡図の色分け用） |
| `stop_plot.py` | 停止イベントの分類結果の図 |
| `output.py` | csv / 航跡図 / 全体図 / 動画 |
| `terrain.py` | 陸地ポリゴンの読み込み・描画（塗りつぶし + 海岸線） |
| `ports.py` | 港・湾の範囲 |
| `analysis_utils.py` | 後処理用の関数（coord_conv を Python に移植した `caldistco` を含む） |
| `port_classify.py`, `guideline.py`, `veering.py`, `CheckWindAssumption.py`, `ElementalManeuvering.py`, `MultiPlot.py` | 後処理（DXT の出力を使用）。入出力先は `config.py` に従う（新方式の出力を読む） |

## 着桟経路の抽出

船速だけでは港内の待機と着桟を区別できないため、停止を検出してから種類を判定し、着桟した停止を基準に経路を切り出す。
閾値はすべて `config.py` にあり、いずれも初期値である。

### 1. 停止の検出
補完データ（AIS停止中に直前値で埋めた分）は使わず、実測データだけで判定する。船速は `ships.py` の `speed_source` に従う。

| 条件 | 設定 | 初期値 |
|---|---|---:|
| 対地船速 | `STOP_SPEED_KT` 未満 | 0.5 kt |
| 船位の最大2点間距離 | `STOP_MAX_DISPLACEMENT_M` 以下 | 30 m |
| 実測での継続時間 | `STOP_MIN_DURATION_MIN` 以上 | 10 min |

- `STOP_NOISE_MIN`（3分）以下の船速の超過は、船位が動いていなければ停止の継続とみなす。単発の船位の飛びは除く。
- `STOP_MERGE_GAP_MIN`（10分）以内に同じ位置で再び止まった停止はまとめる。
- `MAX_BRIDGE_GAP_MIN`（30分）を超える欠測の前後はつながない。直前に `STOP_CENSORED_MIN_MIN`（3分）以上止まっていれば記録する。
- 錨泊の振れ回りは別の条件（`SWING_*`: 1.5 kt 未満、500 m 以内、30分以上）で検出する。海岸線に近い停止は対象から外す。
  中に停止を含む場合は、全体が `ANCHOR_MIN_DURATION_MIN` 以上のときだけ1つにまとめる。一方向に流され続けている場合は停止としない。

### 2. 停止の分類
d は船体中央から海岸線までの最短距離 [m]。角度差は海岸線の方向とジャイロ船首方位の差（180度周期）。時間は実測の分数。

| 分類 | 条件 |
|---|---|
| `berthed` | d ≤ B/2 + `BERTH_DISTANCE_TOLERANCE_M`（20）、角度差 ≤ `BERTH_HEADING_TOLERANCE_DEG`（15）、`BERTH_MIN_DURATION_MIN`（60分）以上 |
| `waiting` | `WAITING_MAX_DURATION_MIN`（60分）未満で、岸壁から離れているか海岸線に平行でない |
| `anchoring` | 岸壁から離れて `ANCHOR_MIN_DURATION_MIN`（120分）以上、かつ振れ回りがある（船位の広がりが30 m超、または船首方位の変動が20度以上） |
| `unknown` | 上のどれにも決められないもの。理由は `judgment_reason` |

- 海岸線の方向は、最近点から L/2 以内（ばらつく場合は L/4 以内）の海岸線を長さで重み付けした平均。`COAST_MIN_CONSISTENCY` 未満なら判定不能。
- 同じバース（`SAME_BERTH_DISTANCE_M` 以内で、`SAME_BERTH_MAX_EXCURSION_M` を超えて離れない）での停止は1回の着桟とし、最初の停止を着桟完了とする。
- `CLUSTERING_ENABLED = True` で DBSCAN による `cluster_id` を付ける。分類には使わない。

### 3. 切り出し範囲
終点はすべて着桟完了の20分後。途中の待機は削除せず、経路も分けない。

| `voyage_type` | 条件 | 始点 |
|---|---|---|
| `anchorage_arrival` | 着桟前120分以内に錨地を出発 | 出発の10分前 |
| `direct_arrival` | 120分以内に錨地・バースからの出発がない | 着桟完了の120分前 |
| `shift` | 直前のバースから10 km以内・6時間以内の移動 | 出発の10分前 |
| `port_to_port` | 120分以内に、`shift` に当たらない別のバースを出発 | 出発の10分前 |
| `undetermined` | 途中に `unknown` の停止がある、または長い欠測・データ不足で出発を確認できない | 上に準じる |

- 着桟前に30分を超える欠測がある場合は、その直後から切り出し、`is_truncated` を True にする。
- 着桟が確定しない候補は `csv_ambiguous/` に出力し、`voyage_events.csv` の `confidence` を `ambiguous` とする。確定した経路の途中に含まれる候補は重複して出力しない。

### 出力の互換性
- csv の列・単位・文字コードと、ファイル名 `日付_時刻_港名_beathing`（時刻は着桟完了）は従来どおり。シフトも `_beathing` とし、種類は `voyage_events.csv` で区別する。`_lowspeed2` は出力しない。
- `cache/df_rest_all.pickle` の先頭5列は従来と同じ。末尾に `stop_type` と `event_id` を追加した。`port_classify.py` は、従来と同じく全種類の停止を数える。
- `Psi[rad]` の列名は従来のままだが、値の単位は従来から度である。平均は0/360度をまたいでも正しい円周平均に変えた。
- `ALL_FILE_READ = 1` のとき、入力ファイルや船の諸元が変わっていれば自動で読み直す。停止の判定は毎回計算する。
- 航跡図の色: 灰=欠測、青=航行(10 kt以上)、赤=停止、緑=着桟経路、橙=低速。

### 入力処理の修正（`input_data.py`）
- 同じ日の2回目以降の欠測で、直前値ではなくそれより前の時刻の位置を補完に使っていた。
- 23:59 に追加する仮の行が `AIS_OFF` に含まれず、実測として扱われていた。
- `OBSERVED`（実測か）と `GYRO_VALID`（ジャイロ方位が有効か）を追加した。

## 検証

```
cd DXT_custom/tests
python -m unittest
```

仮想の時系列だけを使い、実船データは読まない。錨泊からの着桟、短時間・長時間の待機、直接入港、シフト、日またぎ、欠測、船位・船速の誤差を含む。

秋田港の実地形に仮想航跡を置き、2020-12-21 の事例（14:18 の待機後に着桟）を模擬した。
旧方式は待機を `beathing`、実際の着桟を `lowspeed2` と判定した。新方式は待機を `waiting`、後の停止を `berthed` とし、1つの経路として抽出した。

## 残る課題
- 実船データでは未検証。特に `BERTH_MIN_DURATION_MIN`、`BERTH_DISTANCE_TOLERANCE_M`、錨泊の条件は、`stop_events.csv` と `stop_map/` を見て調整が必要。
- 地形データにない桟橋・ドルフィン・シーバースや、新しい埋立地での着桟は `berthed` にならず、`unknown`（曖昧な候補）になる。
- 60分未満で離桟した着桟も曖昧な候補になる。
- 振れ回りのほとんどない錨泊は `unknown` になる。
- 120分の範囲より前に錨地を出た場合は `direct_arrival` になる。
