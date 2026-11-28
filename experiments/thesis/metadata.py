"""Recompute thesis dataset metadata from the complete TSV files.

Run from any directory with ``python3 experiments/thesis/metadata.py``.
This reports the input as stored; coordinates are never rebased or sampled.
"""

from __future__ import annotations

import argparse
import hashlib
import json
from collections import Counter
from datetime import date, timedelta
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
DATASETS = (
    ("chicago", "Chicago Crime", "chicago_crime_3d_bs0p020", 3),
    ("nypd", "NYPD", "nyc_crime_3d_bs0p010", 3),
    ("nyc311", "NYC 311", "nyc_311_3d_bs0p010", 3),
    ("usgs", "USGS", "usgs_eq_4d_california_blat0.5_blon0.5_bdep35", 4),
)


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def profile_dataset(key: str, name: str, stem: str, dimensions: int) -> dict:
    path = ROOT / "experiments/data" / f"{stem}.tsv"
    meta_path = path.with_name(f"{stem}_meta.json")
    metadata = json.loads(meta_path.read_text(encoding="utf-8"))
    coordinates: set[tuple[int, ...]] = set()
    nonempty_coordinates: set[tuple[int, ...]] = set()
    axis_values: list[set[int]] = [set() for _ in range(dimensions)]
    items: Counter[int] = Counter()
    basket_sizes: Counter[int] = Counter()
    rows = blank_lines = comment_lines = duplicates = repeated_items = 0
    with path.open(encoding="utf-8") as stream:
        for line_number, raw in enumerate(stream, 1):
            line = raw.rstrip("\r\n")
            if not line.strip():
                blank_lines += 1
                continue
            if line.lstrip().startswith("#"):
                comment_lines += 1
                continue
            fields = line.split("\t")
            if len(fields) != dimensions + 1:
                raise ValueError(f"{path}:{line_number}: expected {dimensions + 1} columns")
            coordinate = tuple(int(value) for value in fields[:dimensions])
            if any(value < 0 for value in coordinate):
                raise ValueError(f"{path}:{line_number}: negative coordinate")
            row_items = [int(value) for value in fields[-1].split(",") if value.strip()]
            basket = set(row_items)
            repeated_items += len(row_items) - len(basket)
            rows += 1
            duplicates += coordinate in coordinates
            coordinates.add(coordinate)
            if basket:
                nonempty_coordinates.add(coordinate)
            for values, value in zip(axis_values, coordinate):
                values.add(value)
            items.update(basket)
            basket_sizes[len(basket)] += 1
    if not rows:
        raise ValueError(f"{path}: no data rows")

    axes = []
    declared_keys = ("n_weeks", "n_lat_bins", "n_lon_bins", "n_dep_bins")
    notes = []
    for index, values in enumerate(axis_values):
        low, high = min(values), max(values)
        declared = metadata.get(declared_keys[index])
        extent, span = high + 1, high - low + 1
        axes.append({
            "name": ("time", "latitude", "longitude", "depth")[index],
            "min": low, "max": high,
            "zero_origin_extent": extent, "observed_span": span,
            "distinct_values": len(values),
            "metadata_key": declared_keys[index], "metadata_value": declared,
        })
        if low:
            notes.append(f"Axis {index} starts at {low}; zero-origin extent {extent} differs from observed span {span}.")
        if declared is not None and declared != extent:
            notes.append(f"{declared_keys[index]}={declared} differs from TSV zero-origin extent {extent}. "
                         + ("The metadata counts the observed time span."
                            if index == 0 and declared == span
                            else "The metadata describes configured bins, including bins with no observed cell."))
    if metadata.get("n_cells") != len(nonempty_coordinates):
        notes.append(f"n_cells={metadata.get('n_cells')} differs from nonempty coordinate count {len(nonempty_coordinates)}.")
    if duplicates:
        notes.append(f"There are {duplicates} duplicate-coordinate rows; row and cell counts differ.")
    time_bin_days = metadata.get("time_bin_days", 7)
    base_date = date.fromisoformat(metadata["base_date"])
    first_bin_start = base_date + timedelta(days=axes[0]["min"] * time_bin_days)
    last_bin_end = base_date + timedelta(days=(axes[0]["max"] + 1) * time_bin_days)
    if key == "nyc311":
        notes.append("The source label says 2018-2022, but this TSV contains time bins 104-260 only. "
                     "Do not describe it as containing observations for all 261 weeks.")
    source_info = {key: value for key, value in metadata.items()
                   if key not in {"crime_types", "offense_types", "complaint_types"}}
    return {
        "id": key, "name": name, "dimensions": dimensions,
        "path": str(path.relative_to(ROOT)), "sha256": sha256(path),
        "metadata_path": str(meta_path.relative_to(ROOT)), "metadata_sha256": sha256(meta_path),
        "data_rows": rows, "blank_lines": blank_lines, "comment_lines": comment_lines,
        "empty_basket_rows": basket_sizes[0], "distinct_coordinates": len(coordinates),
        "nonempty_coordinates": len(nonempty_coordinates), "duplicate_coordinate_rows": duplicates,
        "duplicate_items_within_rows": repeated_items, "item_count": len(items),
        "item_ids": sorted(items), "item_cell_counts": dict(sorted(items.items())),
        "total_item_memberships": sum(items.values()),
        "mean_basket_size": sum(items.values()) / rows,
        "basket_size_histogram": dict(sorted(basket_sizes.items())),
        "axes": axes, "time_bin_days": time_bin_days,
        "observed_time_bin_coverage": {"start_inclusive": first_bin_start.isoformat(),
                                       "end_exclusive": last_bin_end.isoformat()},
        "source_metadata": source_info, "notes": notes,
    }


def markdown(profiles: list[dict]) -> str:
    lines = ["# 修士論文用データセットの再計測", "",
             "生成: `python3 experiments/thesis/metadata.py`。TSV全行を読み，サンプリング・座標の再基準化は行わない。",
             "非空セル数は元イベント数ではない。同一セル内の重複カテゴリは集合化されているため，支持度はカテゴリを含むセルの数を数える。",
             "軸の実装上の長さは `max + 1`，観測範囲の幅は `max − min + 1` とする。空セルも座標領域に含む。", "",
             "| データ | 非空セル数 | アイテム数 | 軸長 max+1 | 観測範囲幅 | 平均バスケット長 |",
             "|---|---:|---:|---|---|---:|"]
    for profile in profiles:
        extent = " × ".join(str(axis["zero_origin_extent"]) for axis in profile["axes"])
        span = " × ".join(str(axis["observed_span"]) for axis in profile["axes"])
        lines.append(f"| {profile['name']} | {profile['nonempty_coordinates']:,} | {profile['item_count']} | {extent} | {span} | {profile['mean_basket_size']:.4f} |")
    for profile in profiles:
        lines += ["", f"## {profile['name']}", "",
                  f"- 入力: `{profile['path']}`",
                  f"- SHA-256: `{profile['sha256']}`",
                  f"- メタデータSHA-256: `{profile['metadata_sha256']}`",
                  f"- 座標重複行: {profile['duplicate_coordinate_rows']}，空バスケット行: {profile['empty_basket_rows']}，行内重複アイテム: {profile['duplicate_items_within_rows']}",
                  f"- アイテム所属総数: {profile['total_item_memberships']:,}",
                  f"- 観測時間ビンが覆う範囲: [{profile['observed_time_bin_coverage']['start_inclusive']}, {profile['observed_time_bin_coverage']['end_exclusive']})。元イベント日時の最小・最大とは区別する。", "",
                  "| 軸 | 最小 | 最大 | max+1 | 観測範囲幅 | 観測値種類数 | メタデータ |",
                  "|---|---:|---:|---:|---:|---:|---:|"]
        for axis in profile["axes"]:
            lines.append(f"| {axis['name']} | {axis['min']} | {axis['max']} | {axis['zero_origin_extent']} | {axis['observed_span']} | {axis['distinct_values']} | {axis['metadata_value']} |")
        if profile["notes"]:
            lines += [""] + [f"- {note}" for note in profile["notes"]]
    return "\n".join(lines) + "\n"


def latex(profiles: list[dict]) -> str:
    lines = ["% Generated by experiments/thesis/metadata.py; do not edit numbers manually.",
             r"\begin{table}[tb]", r"\centering", r"\small",
             r"\caption{実データの再計測統計。軸長はTSV座標の最大値に1を加えた値であり，非空セル数は元イベント数とは異なる。}",
             r"\label{tab:dataset_metadata}", r"\begin{tabular}{lrrl}", r"\toprule",
             r"データ & 非空セル数 & アイテム数 & 軸長（時間，空間） \\", r"\midrule"]
    for profile in profiles:
        extent = r" \times ".join(str(axis["zero_origin_extent"]) for axis in profile["axes"])
        lines.append(f"{profile['name']} & {profile['nonempty_coordinates']:,} & {profile['item_count']} & ${extent}$ " + r"\\")
    lines += [r"\bottomrule", r"\end{tabular}", r"\par\smallskip", r"\begin{minipage}{0.98\linewidth}\footnotesize",
              r"NYC 311の時間座標は104--260であり，観測範囲は157週，ゼロ起点の軸長は261である。NYPDとNYC 311の経度軸は，設定上の58ビンに対して観測座標の最大値が56であり，実装上の軸長は57となる。USGSの深度軸は設定上の20ビンに対して観測座標が0--2であり，実装上の軸長は3となる。",
              r"\end{minipage}", r"\end{table}"]
    return "\n".join(lines) + "\n"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--report-dir", type=Path, default=ROOT / "experiments/reports")
    parser.add_argument("--table", type=Path, default=ROOT / "paper/高安奏多/table/dataset_metadata.tex")
    args = parser.parse_args()
    profiles = [profile_dataset(*spec) for spec in DATASETS]
    args.report_dir.mkdir(parents=True, exist_ok=True)
    args.table.parent.mkdir(parents=True, exist_ok=True)
    report = {"schema_version": 1, "generator": "experiments/thesis/metadata.py", "datasets": profiles}
    (args.report_dir / "thesis_metadata.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (args.report_dir / "thesis_metadata.md").write_text(markdown(profiles), encoding="utf-8")
    args.table.write_text(latex(profiles), encoding="utf-8")
    print(json.dumps([{key: profile[key] for key in ("id", "nonempty_coordinates", "item_count", "mean_basket_size", "sha256", "notes")} for profile in profiles], ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
