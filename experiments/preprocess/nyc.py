"""Shared NYC weekly-grid conversion, preserving the original CSV/TSV contracts."""

import csv
import json
import math
from collections import defaultdict
from dataclasses import dataclass
from datetime import date, datetime
from pathlib import Path

BASE_DATE = date(2018, 1, 1)
DEFAULT_BIN_SIZE = 0.01
NYC_LAT_MIN, NYC_LAT_MAX = 40.49, 40.92
NYC_LON_MIN, NYC_LON_MAX = -74.27, -73.69


@dataclass(frozen=True)
class Source:
    date_field: str
    item_field: str
    prefix: str
    description: str
    item_label: str
    suggested_threshold: int


def _coordinates(row):
    try:
        lat, lon = float(row['latitude']), float(row['longitude'])
    except (ValueError, KeyError):
        return None
    if NYC_LAT_MIN <= lat <= NYC_LAT_MAX and NYC_LON_MIN <= lon <= NYC_LON_MAX:
        return lat, lon
    return None


def convert(source: Source, raw: Path, out_dir: Path, bin_size: float) -> None:
    """Convert one NYC CSV; keep historical category IDs, clipping and metadata."""
    out_dir.mkdir(parents=True, exist_ok=True)
    n_lat_bins = math.ceil((NYC_LAT_MAX - NYC_LAT_MIN) / bin_size)
    n_lon_bins = math.ceil((NYC_LON_MAX - NYC_LON_MIN) / bin_size)
    suffix = f'bs{bin_size:.3f}'.replace('.', 'p')
    out_tsv = out_dir / f'{source.prefix}_3d_{suffix}.tsv'
    out_meta = out_dir / f'{source.prefix}_3d_{suffix}_meta.json'
    print(f'グリッド: lat {NYC_LAT_MIN}~{NYC_LAT_MAX} ({n_lat_bins}bins) '
          f'× lon {NYC_LON_MIN}~{NYC_LON_MAX} ({n_lon_bins}bins)')

    # The original first pass includes valid coordinates even if the date is bad.
    print(f'Step 1: {raw} をスキャンしてアイテム種別を収集 ...')
    types = set()
    n_raw = 0
    with raw.open() as src:
        for row in csv.DictReader(src):
            if _coordinates(row) is None:
                continue
            item = row.get(source.item_field, '').strip()
            if item:
                types.add(item)
            n_raw += 1
    type_to_id = {item: index + 1 for index, item in enumerate(sorted(types))}
    print(f'  有効イベント数（フィルタ後）: {n_raw:,}')
    print(f'  {source.item_label} 種別数: {len(type_to_id)}')

    print('Step 2: グリッドセルへ集約 ...')
    cells = defaultdict(set)
    n_skipped = 0
    with raw.open() as src:
        for row in csv.DictReader(src):
            date_str = row.get(source.date_field, '').strip()
            item = row.get(source.item_field, '').strip()
            coords = _coordinates(row)
            if coords is None or not item or item not in type_to_id:
                n_skipped += 1
                continue
            try:
                dt = datetime.fromisoformat(date_str.replace('T', ' ').split('.')[0])
            except ValueError:
                n_skipped += 1
                continue
            lat, lon = coords
            week = (dt.date() - BASE_DATE).days // 7
            lat_bin = max(0, min(int((lat - NYC_LAT_MIN) / bin_size), n_lat_bins - 1))
            lon_bin = max(0, min(int((lon - NYC_LON_MIN) / bin_size), n_lon_bins - 1))
            cells[(week, lat_bin, lon_bin)].add(type_to_id[item])

    n_cells = len(cells)
    weeks = {week for week, _, _ in cells}
    week_range = (min(weeks), max(weeks))
    n_weeks = week_range[1] - week_range[0] + 1
    avg_items = sum(len(items) for items in cells.values()) / n_cells
    print(f'  スキップ: {n_skipped:,}')
    print(f'  グリッドセル数: {n_cells:,}')
    print(f'  週範囲: {week_range[0]} ~ {week_range[1]} ({n_weeks} 週)')
    print(f'  平均 items/cell: {avg_items:.2f}')

    print(f'Step 3: TSV 出力 → {out_tsv}')
    with out_tsv.open('w') as dst:
        dst.write('# t\tx\ty\titems...\n')
        for (week, lat_bin, lon_bin), items in sorted(cells.items()):
            items_str = ','.join(map(str, sorted(items)))
            dst.write(f'{week}\t{lat_bin}\t{lon_bin}\t{items_str}\n')

    meta = {
        'source': source.description,
        'bin_size_deg': bin_size,
        'base_date': BASE_DATE.isoformat(),
        'bbox': {'lat_min': NYC_LAT_MIN, 'lat_max': NYC_LAT_MAX,
                 'lon_min': NYC_LON_MIN, 'lon_max': NYC_LON_MAX},
        'n_raw_events': n_raw,
        'n_skipped': n_skipped,
        'n_cells': n_cells,
        'n_weeks': n_weeks,
        'week_range': week_range,
        'n_lat_bins': n_lat_bins,
        'n_lon_bins': n_lon_bins,
        f'n_{source.item_label}_types': len(type_to_id),
        f'{source.item_label}_types': type_to_id,
        'grid_dims': f'week({n_weeks}) x lat_bin({n_lat_bins}) x lon_bin({n_lon_bins})',
        'axes_note': '全軸が順序/比例尺度。スライディングウィンドウの地理的近傍が成立。',
    }
    with out_meta.open('w') as dst:
        json.dump(meta, dst, indent=2, ensure_ascii=False)
    print(f'\n完了:\n  {out_tsv}  ({n_cells:,} 行)\n  {out_meta}')
    print(f'\n推奨実験設定 (bin_size={bin_size:.3f}°):')
    print(f'  --n-dims 3  --window 4,3,3  --threshold {source.suggested_threshold}  --max-length 2')
    print(f'  グリッドサイズ: {n_weeks} × {n_lat_bins} × {n_lon_bins}')
