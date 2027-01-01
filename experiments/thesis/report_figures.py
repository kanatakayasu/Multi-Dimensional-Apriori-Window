"""Render archived A--E report figures without running mining experiments.

Plotting dependencies are loaded only when make_figures is called.
"""

from __future__ import annotations

from collections import defaultdict
import json
import math
from pathlib import Path

from experiments.thesis.report_tables import DISPLAY_METHODS, number


def project_rows(rows, pattern, spatial_span):
    """Project covered cells, merging time intervals at each first-axis start.

    Rectangles use half-open drawing edges for closed integer cells. Merging
    here changes only the visualization union, never the reported number of
    original interval components. No observation bounds are consulted.
    """
    pattern = tuple(pattern)
    intervals_by_start = defaultdict(list)
    components = 0
    for row in rows:
        if tuple(sorted(row["pattern"])) != pattern:
            continue
        if not row["spatial_start"]:
            raise ValueError("Time-space projection requires a spatial axis")
        components += 1
        intervals_by_start[row["spatial_start"][0]].append((row["start"], row["end"] + 1))
    rectangles = []
    for start, intervals in sorted(intervals_by_start.items()):
        merged = []
        for left, right in sorted(intervals):
            if merged and left <= merged[-1][1]:
                merged[-1] = (merged[-1][0], max(merged[-1][1], right))
            else:
                merged.append((left, right))
        rectangles.extend((left, right, start, start + spatial_span + 1) for left, right in merged)
    return dict(rectangles=rectangles, source_components=components)


def make_figures(report, output_dir):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.collections import PatchCollection
    from matplotlib.patches import Rectangle
    from matplotlib.ticker import MaxNLocator
    import numpy as np
    import textwrap

    # A 6.4-inch figure scales to about 92% at the thesis's 15-cm text width.
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9, "pdf.fonttype": 42,
                         "axes.labelsize": 9, "axes.titlesize": 9, "xtick.labelsize": 9,
                         "ytick.labelsize": 9, "legend.fontsize": 9, "figure.titlesize": 9,
                         "lines.linewidth": 1.2, "lines.markersize": 4.5})
    artifacts = []

    def means_and_errors(summaries, scale=1):
        values = [summary["mean"] * scale if summary["mean"] is not None else np.nan for summary in summaries]
        errors = [summary["std"] * scale if summary["std"] is not None else np.nan for summary in summaries]
        # Undefined SD (for example n=1) is omitted, not plotted as zero.
        return values, errors if any(np.isfinite(value) for value in errors) else None

    def save(fig, suffix):
        path = output_dir / f"thesis_results_{suffix}.pdf"
        fig.savefig(path, bbox_inches="tight", metadata={"Title": f"{report['run_id']}: Experiment {suffix}",
                                                        "CreationDate": None, "ModDate": None})
        plt.close(fig)
        artifacts.append(str(path))

    aggregates = report["A"]["aggregates"]
    if any(row[key]["n"] for row in aggregates for key in ("pattern_f1", "region_jaccard")):
        families = list(dict.fromkeys(row["family"] for row in aggregates))
        methods = list(dict.fromkeys(row["method"] for row in aggregates))
        fig, axes = plt.subplots(2, 1, figsize=(6.4, 7.0), layout="constrained")
        for axis, metric, title in zip(axes, ("pattern_f1", "region_jaccard"), ("Best pattern F1", "Best region Jaccard")):
            matrix = np.full((len(methods), len(families)), np.nan)
            for row in aggregates:
                y, x = methods.index(row["method"]), families.index(row["family"])
                if row[metric]["mean"] is not None:
                    matrix[y, x] = row[metric]["mean"]
                    axis.text(x, y, f"{number(matrix[y, x])}\n{row[metric]['n']}/{row['expected_conditions']}", ha="center", va="center", fontsize=8, linespacing=1.0,
                              color="white" if matrix[y, x] > .6 else "black")
            cmap = plt.get_cmap("YlGnBu").copy()
            cmap.set_bad("#e5e5e5")
            heatmap = axis.imshow(np.ma.masked_invalid(matrix), vmin=0, vmax=1, cmap=cmap, aspect="auto")
            axis.set(xticks=range(len(families)), xticklabels=[family.replace("A2_", "A2\n") for family in families],
                     yticks=range(len(methods)), yticklabels=[DISPLAY_METHODS.get(method, method) for method in methods], title=title)
            axis.tick_params(axis="x", labelsize=9)
            fig.colorbar(heatmap, ax=axis, fraction=.035)
        fig.suptitle("Per-seed optimum, then mean; labels: score and valid seeds.\n"
                     "Grey: unavailable or not applicable.", fontsize=9)
        save(fig, "A")

    available = [row for row in report["B"] if row["algorithm_seconds"]["mean"] is not None]
    if available:
        fig, axes = plt.subplots(2, 2, figsize=(6.4, 5.2), layout="constrained")
        settings = [("dimension", "(a) Dimension (design deferred)", "Dimensions", "linear"),
                    ("time", "(b) Time-axis scale", "Time-axis bins", "log"),
                    ("space", "(c) Spatial scale", "Spatial-axis bins", "log"),
                    ("items", "(d) Item count", "Distinct items", "linear")]
        for axis, (group, title, xlabel, xscale) in zip(axes.flat, settings):
            prefix = "B_" + group
            rows = sorted((row for row in report["B"] if row["id"].startswith(prefix)),
                          key=lambda row: int(row["id"].removeprefix(prefix)))
            x = [int(row["id"].removeprefix(prefix)) for row in rows]
            values, errors = means_and_errors([row["algorithm_seconds"] for row in rows], 1000)
            axis.set(title=title, xlabel=xlabel, ylabel="Algorithm time (ms)", xscale=xscale)
            if any(np.isfinite(value) for value in values):
                axis.errorbar(x, values, yerr=errors, fmt="o-", capsize=2.5, color="#3977a8")
                axis.set_yscale("log")
                if xscale == "linear":
                    axis.set_xticks(x)
                axis.grid(alpha=.2)
            else:
                axis.text(.5, .5, "No successful timing trial", transform=axis.transAxes,
                          ha="center", va="center", fontsize=9)
                axis.set_xticks([])
                axis.set_yticks([])
        fig.suptitle("Algorithm time: mean and sample SD of successful repeats.\n"
                     "Missing conditions and repeat counts are listed in the tables.", fontsize=9)
        save(fig, "B")

    available = [row for row in report["C"] if row["algorithm_seconds"]["mean"] is not None]
    if available:
        fig, axes = plt.subplots(1, 2, figsize=(6.4, 3.4), layout="constrained")
        rows = report["C"]
        x = np.arange(len(rows))
        labels = [row["id"].replace("-only", "-\nonly") for row in rows]
        values, errors = means_and_errors([row["algorithm_seconds"] for row in rows], 1000)
        axes[0].bar(x, values, yerr=errors, capsize=2.5, color="#3977a8")
        axes[0].set(ylabel="Algorithm time (ms)", yscale="log", title="(a) Timing")
        axes[1].bar(x, [row["counter"]["window_evaluations"] if row["counter"]["status"] == "ok" else np.nan for row in rows], color="#4b9477")
        axes[1].set(ylabel="Window evaluations", yscale="log", title="(b) Separate count build")
        for axis in axes:
            axis.set_xticks(x, labels)
            axis.grid(axis="y", alpha=.2)
        fig.suptitle("Timing mean and sample SD; counts use a separate build.", fontsize=9)
        save(fig, "C")

    available = [row for row in report["D"] if row["delta"] is not None and row["algorithm_seconds"]["mean"] is not None]
    if available:
        fig, panels = plt.subplots(2, 2, figsize=(6.4, 5.4), layout="constrained")
        axes = list(panels.flat)
        for dimension in (1, 2, 3):
            if not any(row["dimensions"] == dimension for row in available):
                continue
            rows = sorted((row for row in report["D"] if row["dimensions"] == dimension and row["delta"] is not None),
                          key=lambda row: row["delta"])
            x = [row["delta"] for row in rows]
            values, errors = means_and_errors([row["algorithm_seconds"] for row in rows], 1000)
            curve = axes[0].errorbar(x, values, yerr=errors, fmt="o-", capsize=2.5, label=f"d={dimension}")
            color = curve.lines[0].get_color()
            memory = [row["peak_rss_bytes"]["max"] / 2**20 if row["peak_rss_bytes"]["max"] is not None else np.nan for row in rows]
            axes[1].plot(x, memory, "o-", color=color, label=f"d={dimension}")
            batch = next(row for row in report["D"] if row["dimensions"] == dimension and row["delta"] is None)
            if batch["algorithm_seconds"]["mean"] is not None:
                axes[0].hlines(batch["algorithm_seconds"]["mean"] * 1000, min(x), max(x), colors=color, linestyles="dashed", alpha=.7)
            if batch["peak_rss_bytes"]["max"] is not None:
                axes[1].hlines(batch["peak_rss_bytes"]["max"] / 2**20, min(x), max(x), colors=color, linestyles="dashed", alpha=.7)
            for axis, metric in zip(axes[2:], ("mean_extra_bins", "eof_fraction")):
                values, errors = means_and_errors([row["delay"][metric] for row in rows])
                axis.errorbar(x, values, yerr=errors, fmt="o-", capsize=2.5, color=color, label=f"d={dimension}")
        labels = [("(a) Timing", "Algorithm time (ms)"), ("(b) Memory", "Maximum RSS (MiB)"),
                  ("(c) Normal-output delay", "Extra delay (bins)"), ("(d) EOF output", "EOF interval fraction")]
        for axis, (title, label) in zip(axes, labels):
            axis.set(title=title, xscale="log", xlabel="Scan interval (bins)", ylabel=label)
            axis.grid(alpha=.2)
        axes[0].set_yscale("log")
        axes[1].set_yscale("log")
        axes[0].legend()
        axes[3].set_ylim(-.02, 1.02)
        fig.suptitle("Dashed: batch. Error bars: sample SD. Delay excludes EOF.\n"
                     "RSS: maximum process high-water mark.", fontsize=9)
        save(fig, "D")
    available = [row for row in report["E"] if row["output"] and row["output"]["visualization"]
                 and len(row["spans"]) >= 2]
    if available:
        columns = 2 if len(available) > 2 else 1
        panel_rows = math.ceil(len(available) / columns)
        height = 3.4 if panel_rows == 1 else 2.4 * panel_rows + .6
        fig, axes = plt.subplots(panel_rows, columns,
                                 figsize=(6.4, height),
                                 squeeze=False, layout="constrained")
        for axis, row in zip(axes.flat, available):
            visual = row["output"]["visualization"]
            with Path(row["output"]["path"]).open(encoding="utf-8") as stream:
                projection = project_rows((json.loads(line) for line in stream if line.strip()),
                                          visual["pattern"], row["spans"][1])
            if projection["source_components"] != visual["interval_components"]:
                raise ValueError("Projection source count differs from successful output summary")
            rectangles = projection["rectangles"]
            patches = [Rectangle((t0, x0), t1 - t0, x1 - x0) for t0, t1, x0, x1 in rectangles]
            axis.add_collection(PatchCollection(patches, facecolor="#3977a8", edgecolor="none", antialiased=False))
            time_bounds = [min(rect[0] for rect in rectangles), max(rect[1] for rect in rectangles)]
            spatial_bounds = [min(rect[2] for rect in rectangles), max(rect[3] for rect in rectangles)]
            spatial_name = row["dataset"].get("axes", [{}, {}])[1].get("name", "first spatial axis")
            axis.set(xlim=time_bounds, ylim=spatial_bounds, xlabel="Time bin",
                     ylabel=spatial_name.replace("_", " ").capitalize() + " bin",
                     title=textwrap.fill(f"{row['name']} | pattern {visual['pattern']}", width=38 if columns == 2 else 70))
            axis.xaxis.set_major_locator(MaxNLocator(integer=True, nbins=6))
            axis.yaxis.set_major_locator(MaxNLocator(integer=True, nbins=6))
            visual.update(figure="thesis_results_E.pdf", projected_rectangles=len(rectangles),
                          plotted_time_bounds=time_bounds, plotted_spatial_bounds=spatial_bounds)
        for axis in list(axes.flat)[len(available):]:
            axis.set_visible(False)
        fig.suptitle("Existential projection; no clipping to observed bounds.\n"
                     "Cell-level category co-occurrence, not simultaneous raw events.", fontsize=9)
        save(fig, "E")
    else:
        # Replace any previous E figure, so a failed rerun cannot leave a stale
        # successful real-data visualization in the manuscript.
        fig, axis = plt.subplots(figsize=(6.4, 2.0), layout='constrained')
        axis.axis('off')
        axis.text(.5, .5, 'No successful real-data timing output available.\n'
                  'See the trial statuses in the results table.', ha='center', va='center')
        save(fig, 'E')
    return artifacts
