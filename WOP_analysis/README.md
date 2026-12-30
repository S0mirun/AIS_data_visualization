# WOP_analysis

入港航跡を保針区間と変針区間に分類し、変針区間の最初の観測点を WOP 候補、最後の観測点を POP 候補として保存する。
操舵角は使わないため、結果は操舵時刻ではなく、船体運動から推定した区間境界である。物標の情報は使わない。

## 実行

```bash
conda activate mypython2
cd AIS_data_visualization
python WOP_analysis/main.py
python WOP_analysis/main.py --methods rot_threshold
python WOP_analysis/main.py --ports Chiba --run-name rot3 --set rot_threshold_deg_min=3.0
```

| オプション | 内容 |
|---|---|
| `--methods` | `rot_threshold` `curvature_threshold` `hmm` から1つ以上 |
| `--ship` | `ships.py` のキー。省略時は `DXT_custom/config.py` の `SHIP_NAME` |
| `--input` / `--output` | 入力・出力ディレクトリ |
| `--ports` / `--routes` | 港フォルダ名（完全一致）/ 航跡ID（部分一致） |
| `--run-name` | 出力先に試行名のフォルダを作る |
| `--overwrite` | 設定や入力が異なる既存の結果を上書きする |
| `--no-plots` | 図を作らない |
| `--set KEY=VALUE ...` | `settings.py` の `DEFAULTS` の任意の項目を変更する |

必要なライブラリは `requirements.txt` を参照。`hmmlearn` は `hmm` を選んだ場合だけ使う。

## 入力

`output/<船名>/stop_event/csv/_all/` の `*_beathing.csv`。なければ `output/<船名>/stop_event/csv/` 以下を再帰検索する。
内容が同一のファイルは1航跡として扱い、`input_report.csv` の `duplicate_files` に記録する。
CSV がない場合は `DXT_custom/DXT.py` を `CSV_SW = 0` で実行して作成する。

## 処理

1. 末尾の低速区間の平均位置を着桟地点 B とする。安定した区間がない航跡は理由を記録して除外する。
2. B からの直線距離が最初に 3L 以下になる地点より前だけを分類する。3L 以後の点は微分・平滑化・HMM の学習にも使わない。
3. 欠測、長い間隔、位置の飛び、センサー切替で `run_id` を分け、前後をつながない。
4. ROT（ジャイロ方位の時間微分）と曲率（位置から算出）を求める。符号は右回頭が正。
5. 手法ごとに分類し、共通の後処理（同方向の結合、短時間・小角度の除去。既定は全て無効）をかける。

| 判定対象外の理由 (`unknown_reason`) | 条件 |
|---|---|
| `low_speed` | 対地速力が `min_cog_speed_kt` 未満（3手法共通） |
| `gyro_zero_suspected` | ジャイロ方位がちょうど 0.0° で、前後から補間した方位と `gyro_zero_tolerance_deg` を超えて異なる |
| `hold_suspected` | 航行中なのに位置・方位・速力が前の行と完全に同一 |
| `position_outlier` / `invalid_position` / `invalid_heading` / `invalid_speed` | 位置の飛び / 無効値 |
| `isolated_point` | 連続する点がなく微分できない |
| `curvature_unavailable` | 曲率だけ計算できない（曲率閾値法のみ） |
| `hmm_not_fitted` | HMM が成立しなかった（理由は `method_summary.csv`） |
| `beyond_cutoff` | 3L 以後 |

HMM は、収束しない場合、一方の状態の点数が `hmm_min_state_points` 未満の場合、2状態の平均|ROT|の差が
`hmm_min_mean_gap_deg_min` 未満の場合に不成立とし、二値に割り付けない。学習と分類には同じ航跡を使う。

## 出力

`output/<船名>/WOP_analysis/`（`--run-name` 指定時はその下）

| ファイル | 内容 |
|---|---|
| `config.json` | 設定、船の諸元、入力のハッシュ、ライブラリの版 |
| `input_report.csv` | 時間間隔、欠測・重複、着桟地点の推定方法、3L 地点、除外理由 |
| `preprocessed_points.csv` | 全点の座標・方位・速力・ROT・曲率・B までの距離 |
| `method_summary.csv` | 手法ごとの変針区間数、WOP/POP 数、判定対象外の点数 |
| `<手法>/classified_points.csv` | 後処理前 (`label_raw`) と後処理後 (`label`) の分類 |
| `<手法>/classified_segments.csv` | 区間の時刻、位置、回頭角、ROT・曲率の統計、境界の確定可否 |
| `<手法>/wop_pop.csv` | WOP/POP 候補と、隣接する保針点の時刻・位置 |
| `<手法>/postprocess_log.csv` | 結合・除去した区間 |
| `<手法>/routes/*.png` | 航跡図と時系列 |
| `hmm/` | 上記に加え、学習スコア、状態平均、遷移行列、事後確率 |
| `comparison/` | 手法比較図と、時刻の重なりによる変針区間の対応表 `turn_overlap.csv` |

各表は `ship_name, route_id, run_id, point_index, source_row` で対応付けられる。`segment_id` は手法内の通し番号、
`turn_number` は航跡内の変針番号で図の番号と一致する。

航跡の先頭、3L、欠測、判定対象外の点に接する境界は WOP/POP 候補にせず、
`classified_segments.csv` の `wop_censor_reason` / `pop_censor_reason` に理由を残す。
図の中抜きマーカーは、片側の境界が不明な区間、または1点だけの区間の候補である。

## 注意点

- 着桟 CSV の始点は、錨地・バースの出発10分前または着桟の120分前である。それより前の変針は含まれない。
- 着桟かどうか曖昧な候補は `csv_ambiguous/` にあり、既定では対象にしない。使う場合は `--input` で指定する。
- 旧方式の CSV（`output/<船名>/csv/`）を使う場合も `--input` で指定する。
- DXT は1分値に整形するときに欠測を補間する。補間された点は CSV だけでは完全に識別できない。
- 1分間隔の入力では、WOP/POP の時刻の分解能も1分程度である。微分は前後の点を使うので、
  真の開始より1点早く、または閾値の大きさにより遅く検出され得る。`boundary_interval_s` で隣の点との間隔を確認できる。
- 真北（0.0°）付近を航行中の正しい 0.0° が `gyro_zero_suspected` になることがある。`--set detect_gyro_zero=false` で無効にできる。
- 閾値は全て暫定値である。曲率閾値 3.0e-4 1/m は Aarsæther & Moan (2007) を出発点とした値で、同論文の手法の再現ではない。
- 高頻度の入力では `max_gap_s` と `min_cog_distance_m` を周期に合わせて小さくする。後者が大きいままだと曲率が計算されない。
- 片側の境界が不明な区間は、実際の長さが分からないため後処理で除去しない。
- `raw_datas/terrain/` のデータが更新されている場合、最初の描画時に既存処理が `cache/terrain_polygons.npz` を作り直す（数分かかる）。
- 出力には運航データが含まれる。外部へ送信しない。

## テスト

```bash
cd WOP_analysis/tests
python -m unittest
```

合成データだけを使い、実船データは読まない。
