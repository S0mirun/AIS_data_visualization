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
BUOY_DIR    = os.path.join(RAW_DIR, "buoy")                 # ブイ・灯標の位置と色（S-57 COLOUR）
LEGACY_DIR  =os.path.join(PROJECT_DIR, "Program")          # 旧プログラム（後処理用の補助入力ファイルのみ参照）

ship_status = get_ship_status(SHIP_NAME)
DATA_DIR    = os.path.join(CAPTAIN_DIR, ship_status.data_dir)

## 出力先: DXT_custom と同じ階層の output/<船名>/...
OUT_DIR        = os.path.join(PROJECT_DIR, "output", SHIP_NAME)
CACHE_DIR      = os.path.join(OUT_DIR, "cache")       # df_rest_all.pickle 等
CSV_DIR        = os.path.join(OUT_DIR, "csv")         # 切り出したcsv（港ごと）
TRAJ_DIR       = os.path.join(OUT_DIR, "traj")        # 日ごとの航跡図
MOVIE_DIR      = os.path.join(OUT_DIR, "movie")       # 切り出し区間の動画（港ごと）
OVERVIEW_DIR   = os.path.join(OUT_DIR, "overview")    # 全日の航跡をまとめた図
COORD_PORT_DIR = os.path.join(OUT_DIR, "coordinates_of_port")  # port_classify / veering の出力
POST_DIR       = os.path.join(OUT_DIR, "postprocess")          # その他後処理の図

for _d in (CACHE_DIR, CSV_DIR, COORD_PORT_DIR, POST_DIR):
    os.makedirs(_d, exist_ok=True)
