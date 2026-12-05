"""Paper assets from frozen, antecedent-window EX-2/EX-3 results.

Entry point: gen_figs.py --iccde-ex23-report <report.json>.
Use --iccde-ex23-config to select either or both stages without changing other assets.
EX-2 compares variants; EX-3 varies only T. Historical measurements remain untouched.
Runtime plots exclude the separately timed ordinary Apriori-Window prepass.
"""
from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path
from statistics import mean, stdev

import matplotlib.pyplot as plt
from matplotlib.ticker import LogFormatterMathtext, LogLocator, NullLocator
import numpy as np

from iccde_profile_labels import PROFILE_LABELS


VARIANTS = [
    ("no-interval-no-skip", "Naive", "#2f78b4", ""),
    ("no-interval", "Stride-only", "#559bca", ""),
    ("start-scan", "Pruning-only", "#80b4d7", ""),
    ("full", "Full", "#aed0e5", ""),
]
LABELS = {
    "jpn": {
        **PROFILE_LABELS["jpn"],
        "runtime_ms": "ラグ段階の時間 (ms)", "runtime_s": "ラグ段階の時間 (s)",
        "memory": "ピークRSS (MiB)", "length": "系列長 $T$",
    },
    "eng": {
        **PROFILE_LABELS["eng"],
        "runtime_ms": "Lag-stage runtime (ms)", "runtime_s": "Lag-stage runtime (s)",
        "memory": "Peak RSS (MiB)", "length": "Sequence length $T$",
    },
}
SCALE_SERIES = [
    ("localized", "#245780", "o", "-"),
    ("fragmented", "#4c9ec4", "s", "--"),
    ("misaligned", "#3187ad", "^", "-."),
    ("dense", "#173f61", "D", ":"),
]


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def with_lag_timing(row):
    """Derive paired lag times without changing the frozen measurements.

    Both seed means use the same three trials, so their difference equals the
    mean of trial-wise differences. Compute SD across these paired seed means;
    subtracting the total-time and prepass SDs would not give the lag-time SD.
    """
    per_seed = []
    for seed in row["per_seed"]:
        values = seed["values"]
        total, prepass = values["mining_seconds"], values["prepass_seconds"]
        if not (math.isfinite(total) and math.isfinite(prepass) and 0 <= prepass < total):
            raise ValueError(f"Invalid paired timing: {row['id']} / seed {seed['seed']}")
        per_seed.append({**seed, "values": {**values, "lag_seconds": total - prepass}})
    lag = [seed["values"]["lag_seconds"] for seed in per_seed]
    stats = dict(mean=mean(lag), sd=stdev(lag), min=min(lag), max=max(lag), n=len(lag))
    return {**row, "per_seed": per_seed, "timing": {**row["timing"], "lag_seconds": stats}}


def select_rows(report, config):
    """Select exact paper conditions and reject incomplete or inconsistent data."""
    if (report["execution_status"] != "completed" or report["pilot"] or
            report["support_semantics"] != "antecedent-window-v2"):
        raise ValueError("A completed, non-pilot antecedent-window report is required")
    audit = report["audit"]
    if not audit["complete"] or audit["exact_output_mismatches"] or audit["metric_invariant_failures"]:
        raise ValueError("The source report must pass its output and counter audit")
    base = config["base"]
    params = dict(window_span=base["W"], threshold=base["theta"],
                  min_lag=base["min_lag"], max_lag=base["max_lag"], max_length=None)
    selected = {}

    def take(stage, profile, T, N, variant):
        matches = [r for r in report["conditions"] if
                   r["stage"] == stage and r["source"] == dict(T=T, N=N, profile=profile)
                   and r["params"] == params and r["variant"] == variant
                   and r["ordinary_variant"] == "full"]
        if len(matches) != 1:
            raise ValueError(f"Expected one completed condition: {(stage, profile, T, N, variant)}")
        row = matches[0]
        n = len(config["seeds"])
        if (row["timing_statuses"] != {"ok": n * config["repetitions"]} or
                row["metric_statuses"] != {"ok": n} or row["complete_seeds"] != n):
            raise ValueError(f"Incomplete condition: {row['id']}")
        for metric in ("mining_seconds", "prepass_seconds", "peak_rss_bytes"):
            values = [s["values"][metric] for s in row["per_seed"]]
            summary = row["timing"][metric]
            if not (math.isclose(mean(values), summary["mean"], rel_tol=1e-12) and
                    math.isclose(stdev(values), summary["sd"], rel_tol=1e-12)):
                raise ValueError(f"Seed aggregation mismatch: {row['id']} / {metric}")
        row = with_lag_timing(row)
        selected[row["id"]] = row
        return row

    ablation = {
        profile: {variant: take("EX-2", profile, config["ex2"]["T"], base["N"], variant)
                  for variant, *_ in VARIANTS}
        for profile in config["ex2"]["profiles"]
    }
    if set(config["ex3"]["axes"]) != {"T"}:
        raise ValueError("The current paper reports only the sequence-length axis T")
    scales = {
        profile: [take("EX-3", profile, value, base["N"], "full")
                  for value in config["ex3"]["axes"]["T"]]
        for profile in config["ex3"]["scale_profiles"]
    }
    return ablation, scales, list(selected.values())


def generate(report_path, output, config_path, language="jpn"):
    labels_by_key = LABELS[language]
    report_path, output, config_path = map(Path, (report_path, output, config_path))
    report = json.loads(report_path.read_text())
    config = json.loads(config_path.read_text())
    ablation, scales, selected = select_rows(report, config)
    if not selected:
        raise ValueError("Select at least one EX-2 or EX-3 condition")
    if set(scales) - {p for p, *_ in SCALE_SERIES}:
        raise ValueError("No plot style for a selected scale profile")
    output.mkdir(parents=True, exist_ok=True)
    artifacts = {}

    def finish(fig, name):
        for ax in fig.axes:
            ax.grid(False, which="both")
            ax.spines[:].set_visible(True)
            if ax.get_yscale() == "log":
                ax.yaxis.set_major_locator(LogLocator(base=10, subs=(1.0,)))
                ax.yaxis.set_major_formatter(LogFormatterMathtext(base=10))
                ax.yaxis.set_minor_locator(NullLocator())
        for extension in ("pdf", "png"):
            path = output / f"{name}.{extension}"
            fig.savefig(path, dpi=200, bbox_inches="tight", pad_inches=0.04)
            artifacts[path.name] = digest(path)
        plt.close(fig)

    fonts = ["YuGothic", "DejaVu Sans"] if language == "jpn" else ["DejaVu Sans"]
    with plt.rc_context({"font.family": "sans-serif", "font.sans-serif": fonts,
                         "font.size": 10, "mathtext.fontset": "stix", "pdf.fonttype": 3,
                         "axes.spines.top": True, "axes.spines.right": True,
                         "axes.grid": False}):
        if ablation:
            fig, ax = plt.subplots(figsize=(7.4, 2.9), layout="constrained")
            x = np.arange(len(ablation))
            for i, (variant, label, color, hatch) in enumerate(VARIANTS):
                stats = [rows[variant]["timing"]["lag_seconds"] for rows in ablation.values()]
                means = np.array([s["mean"] * 1000 for s in stats])
                sds = np.array([s["sd"] * 1000 for s in stats])
                positions = x + (i - 1.5) * 0.19
                ax.bar(positions, means, width=0.18, yerr=sds, color=color, hatch=hatch,
                       edgecolor="none", linewidth=0, capsize=2, label=label,
                       error_kw={"elinewidth": 0.7}, zorder=3)
            ax.set(yscale="log", ylim=(10, 15000), ylabel=labels_by_key["runtime_ms"],
                   xticks=x, xticklabels=[labels_by_key[p] for p in ablation])
            ax.tick_params(axis="x", labelsize=9)
            handles, labels = ax.get_legend_handles_labels()
            order = [0, 2, 1, 3]  # Matplotlib fills columns; preserve bar order across rows.
            ax.legend([handles[i] for i in order], [labels[i] for i in order], ncol=2, loc="upper left",
                      frameon=False, fontsize=9, handlelength=1.3, columnspacing=1.5)
            finish(fig, "ex2_ablation")

        xs = config["ex3"]["axes"]["T"]
        scale_plots = [
                ("lag_seconds", 1, labels_by_key["runtime_s"], "ex3_runtime_T"),
                ("peak_rss_bytes", 2**20, labels_by_key["memory"], "ex3_memory_T")]
        for metric, unit, label, name in scale_plots if scales else []:
            fig, ax = plt.subplots(figsize=(3.5, 2.4), layout="constrained")
            for profile, color, marker, linestyle in SCALE_SERIES:
                if profile not in scales:
                    continue
                stats = [r["timing"][metric] for r in scales[profile]]
                ax.errorbar(xs, [s["mean"] / unit for s in stats],
                            yerr=[s["sd"] / unit for s in stats], label=labels_by_key[profile],
                            color=color, marker=marker, linestyle=linestyle, markersize=4,
                            linewidth=1.2, capsize=2, elinewidth=0.8, zorder=3)
            ax.set(xscale="log", yscale="log", xlabel=labels_by_key["length"], ylabel=label)
            ax.xaxis.set_major_locator(LogLocator(base=10, subs=(1.0,)))
            ax.xaxis.set_major_formatter(LogFormatterMathtext(base=10))
            ax.xaxis.set_minor_locator(NullLocator())
            ax.tick_params(labelsize=8)
            ax.legend(frameon=False, fontsize=8 if len(scales) > 2 else 9, loc="upper left")
            finish(fig, name)

    manifest = {
        "run_id": report["run_id"], "support_semantics": report["support_semantics"],
        "language": language, "report": str(report_path), "report_sha256": digest(report_path),
        "scope_config": str(config_path), "scope_config_sha256": digest(config_path),
        "generator_sha256": digest(__file__),
        "selected_conditions": len(selected),
        "selected_trials": len(selected) * len(config["seeds"]) * (config["repetitions"] + 1),
        "seeds": config["seeds"], "timing_repetitions_per_seed": config["repetitions"],
        "error_bars": "Mean and sample SD across five seed means, each from three timing processes",
        "runtime_metric": "lag_seconds",
        "runtime_scope": "Mining time minus the separately measured ordinary Apriori-Window prepass; file I/O excluded",
        "runtime_derivation": "Per-seed mean(mining_seconds) - mean(prepass_seconds), equivalent to mean of paired trial differences; sample SD recomputed across seeds",
        "memory": "Mean per-process peak RSS, including input and collected output; MiB = 2^20 bytes",
        "speedup": "Ratio of mean Naive lag-stage runtime to mean Full lag-stage runtime (not mean of ratios)",
        "variant_labels": {v: label for v, label, *_ in VARIANTS},
        "ex2_profiles": config["ex2"]["profiles"],
        "ex3_profiles": config["ex3"]["scale_profiles"],
        "ex3_axes": ["T"] if scales else [], "artifacts_sha256": artifacts,
        "visual_style": {
            "bar_colors": {v: color for v, _, color, _ in VARIANTS},
            "bar_hatches": False, "bar_outlines": False, "bar_annotations": False,
            "four_sided_frame": True, "gridlines": False,
            "base10_log_ticks": "Powers of ten only, with no minor ticks; all measured points retained",
            "ablation_legend": "Inside upper left, two columns by two rows",
            "scale_layout": "Two separately numbered figures placed side by side in TeX: runtime left, peak RSS right",
            "line_colors": {profile: color for profile, color, _, _ in SCALE_SERIES if profile in scales},
            "line_styles": {profile: dict(marker=marker, linestyle=linestyle)
                            for profile, _, marker, linestyle in SCALE_SERIES if profile in scales},
        },
        "conditions": [{k: r[k] for k in ("id", "stage", "source", "params", "variant", "timing", "counters")}
                       for r in selected],
        "lag_seconds_per_seed": {
            r["id"]: [{"seed": s["seed"], "mean": s["values"]["lag_seconds"]} for s in r["per_seed"]]
            for r in selected
        },
    }
    stage = "ex23" if ablation and scales else "ex2" if ablation else "ex3"
    source_name = f"{stage}_measurement_source.json"
    (output / source_name).write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n")
    stages = "EX-2/EX-3" if ablation and scales else "EX-2" if ablation else "EX-3"
    print(f"Generated {language} {stages} figures: {len(selected)} conditions from {report['run_id']}")
