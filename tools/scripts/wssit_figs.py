"""WSSIT figures and tables from verified, previously measured batch trials."""
from __future__ import annotations

import hashlib
import json
import math
import statistics
import subprocess
from collections import defaultdict
from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.patches import Rectangle
from matplotlib.ticker import LogFormatterMathtext, LogLocator, NullLocator


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def verify_mining_sources(root: Path, report: dict):
    """Validate measured code from its frozen run, even after source relocation."""
    archived = root / 'runs' / report['run_id'] / 'sources'
    verified = {}
    for name, expected in report['environment']['source_sha256'].items():
        if not name.endswith('.rs'):
            continue
        source = archived / name
        if not source.exists():
            source = root / name
        actual = sha(source)
        if actual != expected:
            raise ValueError(f'measured source hash differs: {source}')
        verified[name] = actual
    if not verified:
        raise ValueError('report has no measured Rust sources')
    return verified


def generate(report_path: Path, output: Path):
    root = Path(__file__).resolve().parents[2]
    report_path = report_path.resolve()
    report = json.loads(report_path.read_text())
    assert report["status"] == "completed"
    selected = [r for r in report["conditions"] if r["stage"] in ("EX-2", "EX-3", "EX-4")
                and r["worker"]["mode"] == "batch"]
    assert len(selected) == 15
    trials = [json.loads(line) for line in (report_path.parent / "trials.jsonl").read_text().splitlines()]
    grouped = defaultdict(list)
    for row in selected:
        grouped[row["equality_group"]].append(row)
    audit, comparisons = [], 0
    for rows in grouped.values():
        reference = None
        for row in rows:
            records = [t for t in trials if t["condition"] == row["id"]]
            assert len(records) == row["repetitions"] == 5
            times, rss = [], []
            for trial in records:
                raw_path = root / trial["stdout"]
                assert sha(raw_path) == trial["stdout_sha256"]
                raw = json.loads(raw_path.read_text())
                assert raw["mode"] == "batch" and raw["variant"] == row["worker"]["variant"]
                assert raw["input_fingerprint_fnv1a64"] == row["output"]["input_fingerprint_fnv1a64"]
                assert len(raw["result"]) == row["output"]["patterns"]
                assert sum(len(intervals) for _, intervals in raw["result"]) == row["output"]["intervals"]
                if reference is None:
                    reference = raw["result"]
                else:
                    assert raw["result"] == reference, raw_path
                    comparisons += 1
                assert raw["elapsed_ms"] == trial["elapsed_ms"]
                times.append(raw["elapsed_ms"])
                rss.append(trial["peak_rss_bytes"])
                audit.append({"condition": row["id"], "repeat": trial["repeat"],
                              "stdout": trial["stdout"], "sha256": trial["stdout_sha256"]})
            for actual, expected in [(statistics.mean(times), row["mean_ms"]),
                                     (statistics.stdev(times), row["stdev_ms"]),
                                     (statistics.mean(rss), row["mean_rss_bytes"])]:
                assert math.isclose(actual, expected, rel_tol=1e-12, abs_tol=1e-9)
    source_matches = verify_mining_sources(root, report)
    for filename, expected in report["environment"]["file_sha256"].items():
        assert sha(root / filename) == expected

    output.mkdir(parents=True, exist_ok=True)
    tables = output.parent / "table"
    tables.mkdir(parents=True, exist_ok=True)
    # Use the Japanese font bundled with the TeX distribution used for the paper.
    # Its ASCII filename also avoids Matplotlib Type 3 glyph-name encoding errors.
    font_path = subprocess.check_output(
        ["kpsewhich", "HaranoAjiGothic-Regular.otf"], text=True
    ).strip()
    if not font_path:
        raise RuntimeError("HaranoAjiGothic-Regular.otf was not found by kpsewhich")
    font_manager.fontManager.addfont(font_path)
    font_family = font_manager.FontProperties(fname=font_path).get_name()
    plt.rcParams.update({"font.family": [font_family, "DejaVu Sans"], "font.size": 9,
                         "mathtext.fontset": "stix", "pdf.fonttype": 3, "axes.unicode_minus": False})

    def save(fig, name):
        temporary = output / f".{name}.tmp.pdf"
        fig.savefig(temporary, bbox_inches="tight", pad_inches=0.03)
        temporary.replace(output / f"{name}.pdf")
        plt.close(fig)

    # Directly counted illustration, independent of the implementation under study.
    postings, width, threshold, length = [2, 3, 4, 10, 11, 12], 3, 2, 16
    counts = [sum(l <= t <= l + width for t in postings) for l in range(length)]
    starts = [l for l, c in enumerate(counts) if c >= threshold]
    assert starts == list(range(4)) + list(range(8, 12))
    assert [counts[l] for l in [0, 1, 2, 3, 4, 5, 6, 7, 8]] == [2, 3, 3, 2, 1, 0, 0, 1, 2]
    # Adapt the repeated timelines and horizontal move arrows of the ICCDE
    # ordinary-stride illustration; redraw for this paper's data and notation.
    visual_reference = root / "paper/3_ICCDE2027/jpn/fig/ordinary_stride.pdf"
    fig, axes = plt.subplots(1, 2, figsize=(7.05, 2.35))
    fig.subplots_adjust(left=0.015, right=0.995, top=0.84, bottom=0.04, wspace=0.16)

    def window_row(ax, left, y, label):
        # Extend the frame slightly beyond the end ticks to make the closed
        # interval, including both endpoint observations, visually explicit.
        ax.add_patch(Rectangle((left - 0.13, y - 0.18), width + 0.26, 0.36,
                               facecolor="#e8f0f5", edgecolor="#245780", lw=1.3, zorder=1))
        ax.annotate("", xy=(12.6, y), xytext=(-0.25, y),
                    arrowprops={"arrowstyle": "->", "color": "#b3bac1", "lw": 0.8},
                    zorder=0)
        for t in range(13):
            ax.plot([t, t], [y - 0.04, y + 0.04], color="#b3bac1", lw=0.7, zorder=2)
            ax.text(t, y - 0.28, str(t), ha="center", va="center", fontsize=8)
        ax.scatter(postings, [y] * len(postings), s=21, color="#252c32", zorder=3)
        ax.text(-0.2, y + 0.37,
                label + rf"：窓 $[{left},{left + width}]$、$l={left},\ c={counts[left]}$",
                ha="left", va="center", fontsize=8.5, color="#245780")

    for ax, dense, panel in zip(axes, [True, False], ["a", "b"]):
        current, following = (1, 4) if dense else (4, 7)
        omitted = list(range(current + 1, following))
        assert omitted == ([2, 3] if dense else [5, 6])
        assert all((counts[l] >= threshold) == dense for l in omitted)
        title = r"密集窓：$c=3\geq\theta$" if dense else r"非密集窓：$c=1<\theta$"
        ax.set_title(f"({panel}) {title}", loc="left", fontsize=10, pad=8)
        window_row(ax, current, 1.3, "現在の評価")
        window_row(ax, following, 0, "次の評価")
        ax.annotate("", xy=(following, 0.77), xytext=(current, 0.77),
                    arrowprops={"arrowstyle": "->", "color": "#252c32", "lw": 1.3})
        skip = "$l=" + ",".join(map(str, omitted)) + "$ の評価を省略"
        ax.text(following + 0.3, 0.77, skip, ha="left", va="center", fontsize=8.5)
        message = (r"開始点 $1,2,3$ を密集として記録" if dense else
                   r"$10-W=7$ で再判定（この例では $c=1$）")
        ax.text(6, -0.73, message, ha="center", va="center", fontsize=8.5)
        ax.set(xlim=(-0.35, 12.75), ylim=(-0.94, 1.95))
        ax.axis("off")
    # A PNG preview makes the redrawn figure easy to inspect separately.
    fig.savefig(output / "stride_skipping.png", dpi=220, bbox_inches="tight", pad_inches=0.03)
    save(fig, "stride_skipping")

    fig, axes = plt.subplots(2, 1, figsize=(3.35, 3.0), layout="constrained")
    for ax, axis in zip(axes, ["T", "N"]):
        rows = sorted((r for r in selected if r["stage"] == "EX-2" and r["axis"] == axis),
                      key=lambda r: r["value"])
        ax.errorbar([r["value"] for r in rows], [r["mean_ms"] for r in rows],
                    yerr=[r["stdev_ms"] for r in rows], fmt="o-", color="#245780", ms=4, capsize=3)
        ax.set(xscale="log", yscale="log", ylabel="処理時間 [ms]",
               xlabel="系列長 $T$" if axis == "T" else "アイテム数 $N$")
        if axis == "N":
            ax.set_xticks([r["value"] for r in rows], [str(r["value"]) for r in rows])
            ax.minorticks_off()
        ax.grid(which="major", alpha=0.2)
        ax.spines[["top", "right"]].set_visible(False)
    save(fig, "scalability")

    variants = ["Naive", "Stride-only", "Pruning-only", "Full"]
    ablation = {r["worker"]["variant"]: r for r in selected if r["stage"] == "EX-3"}
    baseline = ablation["Naive"]["mean_ms"]
    ablation_reference = root / "paper/3_ICCDE2027/jpn/fig/ex2_ablation.pdf"
    means = [ablation[v]["mean_ms"] for v in variants]
    deviations = [ablation[v]["stdev_ms"] for v in variants]
    speedups = [baseline / mean for mean in means]
    colors = ["#2f7fbd", "#579ece", "#7eb6df", "#afd3e8"]
    # A single WSSIT input condition: one bar per variant, with no imported
    # ICCDE profile groups or lag-stage measurements.
    lower_limit = 10
    assert all(mean > lower_limit for mean in means)
    fig, ax = plt.subplots(figsize=(3.35, 2.15), layout="constrained")
    ax.bar(range(len(variants)), [mean - lower_limit for mean in means],
           bottom=lower_limit, width=0.62, color=colors, edgecolor="none", zorder=3)
    ax.set(yscale="log", ylim=(lower_limit, 15000), ylabel="処理時間 [ms]",
           xticks=range(len(variants)), xticklabels=variants, xlim=(-0.6, 3.6))
    ax.tick_params(axis="x", labelsize=7.5)
    ax.tick_params(axis="y", labelsize=8)
    ax.yaxis.set_major_locator(LogLocator(base=10, subs=(1.0,)))
    ax.yaxis.set_major_formatter(LogFormatterMathtext(base=10))
    ax.yaxis.set_minor_locator(NullLocator())
    ax.grid(False, which="both")
    fig.savefig(output / "ablation.png", dpi=220, bbox_inches="tight", pad_inches=0.03)
    save(fig, "ablation")

    # Keep the precise values as an auxiliary source table; the paper uses the graph.
    lines = [r"\begin{tabular}{lrr}", r"\toprule", r"構成 & 処理時間 [ms] & 速度比 \\", r"\midrule"]
    for variant in variants:
        r = ablation[variant]
        lines.append(f"{variant} & ${r['mean_ms']:.2f} \\pm {r['stdev_ms']:.2f}$ & "
                     f"{baseline / r['mean_ms']:.1f}\\,$\\times$ \\\\")
    lines += [r"\bottomrule", r"\end{tabular}"]
    (tables / "ablation.tex").write_text("\n".join(lines) + "\n")

    lines = [r"\begin{tabular}{lrrrr}", r"\toprule",
             r"系列 & $T$ & $\theta$ & 集合数 & 区間数 \\", r"\midrule"]
    for name in ["hh113", "mv001"]:
        r = next(r for r in selected if r["id"] == f"ex4-{name}-batch")
        meta = json.loads((root / f"dataset/casas/{name}_0.25h_meta.json").read_text())
        actual = (root / r["worker"]["source"]["path"]).read_text().splitlines()
        assert len(actual) == meta["total_transactions"]
        assert len({i for row in actual for i in row.split()}) == 7
        lines.append(f"{name} & {len(actual):,} & {r['worker']['threshold']} & "
                     f"{r['output']['patterns']} & {r['output']['intervals']:,} \\\\")
    lines += [r"\bottomrule", r"\end{tabular}"]
    (tables / "casas.tex").write_text("\n".join(lines) + "\n")
    manifest = {"prepared_on": "2027-01-01", "run_id": report["run_id"],
                "report": str(report_path.relative_to(root)), "report_sha256": sha(report_path),
                "conditions": selected, "verified_trials": audit,
                "complete_output_comparisons": comparisons, "source_sha256": source_matches,
                "measurement_status": "Reaggregated saved measurements; no new timings taken.",
                "ablation_figure": {"source_stage": "EX-3", "variants": variants,
                                    "mean_ms": means, "sample_sd_ms": deviations,
                                    "speedup_vs_naive": speedups, "y_scale": "log",
                                    "show_error_bars": False, "show_value_labels": False,
                                    "visual_reference": str(ablation_reference.relative_to(root)),
                                    "visual_reference_sha256": sha(ablation_reference)},
                "constructed_example": {"postings": postings, "W": width, "theta": threshold,
                                        "counts": counts, "dense_starts": [[0, 3], [8, 11]],
                                        "output": [[0, 6], [8, 14]],
                                        "illustrated_evaluations": {"dense": [1, 4], "sparse": [4, 7]},
                                        "skipped_starts": {"dense": [2, 3], "sparse": [5, 6]},
                                        "visual_reference": str(visual_reference.relative_to(root)),
                                        "visual_reference_sha256": sha(visual_reference),
                                        "adaptation": "Redrawn repeated timelines and horizontal move arrows; Japanese explanations, WSSIT notation and occurrence sequence."}}
    (output.parent.parent / "doc/manuscript_sources.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n")
    print(f"WSSIT: verified {len(audit)} saved batch trials and {comparisons} complete-output comparisons")
