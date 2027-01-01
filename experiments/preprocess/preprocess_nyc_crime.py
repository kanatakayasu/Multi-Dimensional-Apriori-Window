"""
NYPD Complaint Data を md_pipeline 3D-TSV 形式に変換する前処理スクリプト。

入力: dataset/nyc_crime/complaints.csv
      列: cmplnt_fr_dt, ofns_desc, latitude, longitude

出力: experiments/data/nyc_crime_3d_<suffix>.tsv
      experiments/data/nyc_crime_3d_<suffix>_meta.json

TSV 形式（3次元）: t\tx\ty\titems_comma_separated
  t = sequential week index (2018-01-01 基準, 0-indexed)
  x = latitude  bin (floor((lat - NYC_LAT_MIN) / BIN_SIZE))
  y = longitude bin (floor((lon - NYC_LON_MIN) / BIN_SIZE))
  items = offense type IDs (comma separated, 1-indexed)

各行は (week, lat_bin, lon_bin) セルごとの集約トランザクション。

【軸の尺度】
  t: 順序（週の連番）
  x: 比例（北方向に単調増加する緯度ビン）
  y: 比例（東方向に単調増加する経度ビン）

使い方:
  python3 preprocess_nyc_crime.py [--bin-size 0.01]
"""

import argparse
from pathlib import Path

if __package__:
    from . import nyc
else:
    import nyc

REPO_ROOT = Path(__file__).resolve().parents[2]
RAW = REPO_ROOT / "dataset" / "nyc_crime" / "complaints.csv"
OUT_DIR = REPO_ROOT / "experiments" / "data"

BASE_DATE = nyc.BASE_DATE
DEFAULT_BIN_SIZE = nyc.DEFAULT_BIN_SIZE
NYC_LAT_MIN, NYC_LAT_MAX = nyc.NYC_LAT_MIN, nyc.NYC_LAT_MAX
NYC_LON_MIN, NYC_LON_MAX = nyc.NYC_LON_MIN, nyc.NYC_LON_MAX
SOURCE = nyc.Source(
    date_field='cmplnt_fr_dt', item_field='ofns_desc', prefix='nyc_crime',
    description='NYC Open Data, NYPD Complaint Data Historic 2018-2022', item_label='offense', suggested_threshold=5,
)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description='NYPD Complaint → 3D TSV')
    parser.add_argument('--bin-size', type=float, default=DEFAULT_BIN_SIZE,
                        help=f'緯度・経度ビン幅（度）。デフォルト: {DEFAULT_BIN_SIZE}')
    return parser.parse_args()


def main() -> None:
    nyc.convert(SOURCE, RAW, OUT_DIR, parse_args().bin_size)


if __name__ == '__main__':
    main()
