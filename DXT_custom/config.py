### 対象船舶の選択と入出力パスの一元管理
# DXT.py と後処理スクリプト(guideline.py 等)はすべてここを参照する
import os
from ships import get_ship_status

###########################################
### 対象船舶（ships.py の SHIPS のキー）
SHIP_NAME = "Shin-kyowamaru"
# SHIP_NAME = "Kiyouramaru"
# SHIP_NAME = "Suzukamaru-No.10"
###########################################

BASE_DIR    = os.path.dirname(os.path.abspath(__file__))   # .../DXT_custom
PROJECT_DIR = os.path.dirname(BASE_DIR)                     # .../AIS_data_visualization
RAW_DIR     = os.path.join(PROJECT_DIR, "raw_datas")
CAPTAIN_DIR = os.path.join(RAW_DIR, "captain")              # AISデータ
TERRAIN_DIR = os.path.join(RAW_DIR, "terrain")              # 地図データ（描画・手動海岸線 manual/・キャッシュは terrain/plot_terrain.py で完結）
BUOY_FILE   = os.path.join(RAW_DIR, "buoy_enriched.csv")
LEGACY_DIR  =os.path.join(PROJECT_DIR, "Program")          # 旧プログラム（後処理用の補助入力ファイルのみ参照）

ship_status = get_ship_status(SHIP_NAME)
DATA_DIR    = os.path.join(CAPTAIN_DIR, ship_status.data_dir)

## 出力先: DXT_custom と同じ階層の output/<船名>/stop_event/...
OUT_DIR        = os.path.join(PROJECT_DIR, "output", SHIP_NAME, "stop_event")
CACHE_DIR      = os.path.join(OUT_DIR, "cache")       # df_rest_all.pickle 等
CSV_DIR        = os.path.join(OUT_DIR, "csv")         # 切り出したcsv（港ごと）
AMBIGUOUS_DIR  = os.path.join(OUT_DIR, "csv_ambiguous")
STOP_MAP_DIR   = os.path.join(OUT_DIR, "stop_map")
TRAJ_DIR       = os.path.join(OUT_DIR, "traj")        # 日ごとの航跡図
MOVIE_DIR      = os.path.join(OUT_DIR, "movie")       # 切り出し区間の動画（港ごと）
OVERVIEW_DIR   = os.path.join(OUT_DIR, "overview")    # 全日の航跡をまとめた図
COORD_PORT_DIR = os.path.join(OUT_DIR, "coordinates_of_port")  # port_classify / veering の出力
POST_DIR       = os.path.join(OUT_DIR, "postprocess")          # その他後処理の図
SIMSET_DIR     = os.path.join(OUT_DIR, "SimulationSettings")

for _d in (CACHE_DIR, CSV_DIR, COORD_PORT_DIR, POST_DIR):
    os.makedirs(_d, exist_ok=True)

STOP_SPEED_KT                = 0.5
STOP_MIN_DURATION_MIN        = 10
STOP_MAX_DISPLACEMENT_M      = 30.0
STOP_NOISE_MIN               = 3
STOP_MERGE_GAP_MIN           = 10
STOP_CENSORED_MIN_MIN        = 3
MAX_BRIDGE_GAP_MIN           = 30

SWING_SPEED_KT               = 1.5
SWING_MAX_DISPLACEMENT_M     = 500.0
SWING_MIN_DURATION_MIN       = 30
SWING_MAX_STRAIGHTNESS       = 0.8

BERTH_DISTANCE_TOLERANCE_M   = 20.0
BERTH_HEADING_TOLERANCE_DEG  = 15.0
BERTH_MIN_DURATION_MIN       = 60
COAST_MIN_CONSISTENCY        = 0.6
WAITING_MAX_DURATION_MIN     = 60
ANCHOR_MIN_DURATION_MIN      = 120
ANCHOR_MIN_HEADING_RANGE_DEG = 20.0

PRE_DEPARTURE_MARGIN_MIN     = 10
POST_BERTHING_MARGIN_MIN     = 20
DIRECT_ARRIVAL_LOOKBACK_MIN  = 120
SAME_BERTH_DISTANCE_M        = 100.0
SAME_BERTH_MAX_EXCURSION_M   = 300.0
SHIFT_MAX_DISTANCE_M         = 10000.0
SHIFT_MAX_DURATION_MIN       = 360

CLUSTERING_ENABLED           = False
CLUSTER_EPS_M                = 100.0
CLUSTER_MIN_SAMPLES          = 3
