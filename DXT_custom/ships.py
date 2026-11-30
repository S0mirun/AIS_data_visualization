
import numpy as np

SHIPS = {
    "Shin-kyowamaru": {
        "data_dir": "【秘密情報】新共和丸",
        "L": 103.8,
        "B": 16.0,
        "X_gps": 14.0,
        "Y_gps": 24.0,
        "K_prime": 1.63,
        "T_prime": 5.19,
        "delta_max": 30, #度
    },
    "Kiyouramaru":{
        "data_dir": "[431022566]清浦丸",
        "L": 111.62,
        "B": 17.80,
        "d": 8.40,
        "X_gps": None,
        "Y_gps": None,
        "speed_source": "POSITION",  # 生データの GPS船速 が全て +0.0 のため
    },
    "Suzukamaru-No.10":{
        "data_dir": "[431015824]第十鈴鹿丸",
        "L": 43.985,
        "B": 8.2,
        "X_gps": None,
        "Y_gps": None,
    },
}

REQUIRED_KEYS = ("data_dir", "L", "B")


class ShipStatus:
    """旧 subroutine.ship_status と同じ属性 (Lpp, B, shape) を持つ船舶情報"""

    def __init__(self, name, spec):
        missing = [k for k in REQUIRED_KEYS if spec.get(k) is None]
        if missing:
            raise ValueError(f"ships.py の '{name}' に未設定の項目があります: {missing}")
        self.name     = name
        self.spec     = dict(spec)
        self.data_dir = spec["data_dir"]
        self.Lpp      = float(spec["L"])
        self.B        = float(spec["B"])
        ## GPSアンテナ位置が未設定(None)の場合は船体中央にあると仮定する（中央位置への補正量が0になる）
        self.gps_assumed_midship = []
        if spec.get("X_gps") is None:
            self.X_gps = self.B / 2
            self.gps_assumed_midship.append("X_gps")
        else:
            self.X_gps = float(spec["X_gps"])
        if spec.get("Y_gps") is None:
            self.Y_gps = self.Lpp / 2
            self.gps_assumed_midship.append("Y_gps")
        else:
            self.Y_gps = float(spec["Y_gps"])
        if self.gps_assumed_midship:
            print(f"NOTE: '{name}' の {self.gps_assumed_midship} が未設定のため、GPSアンテナは船体中央にあると仮定します "
                  f"(X_gps = B/2 = {self.X_gps}, Y_gps = L/2 = {self.Y_gps})")
        ## 操船状況の判定に使う速度
        self.speed_source = spec.get("speed_source") or "GPS"
        if self.speed_source not in ("GPS", "LOG", "POSITION"):
            raise ValueError(f"ships.py の '{name}' の speed_source は 'GPS', 'LOG', 'POSITION' のいずれか: {self.speed_source}")

        ## 描画用の船形（緯度経度スケール）: 旧 ship_status と同じ計算
        self.L_latlon = self.Lpp * 0.0000090138
        self.B_latlon = self.B   * 0.0000109544
        X = np.array([-self.L_latlon/2, self.L_latlon/4, self.L_latlon/2, self.L_latlon/4, -self.L_latlon/2, -self.L_latlon/2])
        Y = np.array([-self.B_latlon/2, -self.B_latlon/2, 0, self.B_latlon/2, self.B_latlon/2, -self.B_latlon/2])
        self.X = X
        self.Y = Y
        self.R     = (X ** 2 + Y ** 2) ** (1/2)
        self.THETA = np.arctan2(Y, X)
        self.shape = {
            'R': self.R[:],
            'THETA': self.THETA[:],
            'INTERVAL': 12
        }

    def __getitem__(self, key):
        return self.spec[key]


def get_ship_status(name):
    if name not in SHIPS:
        raise KeyError(f"ships.py に '{name}' がありません。登録済み: {list(SHIPS)}")
    return ShipStatus(name, SHIPS[name])
