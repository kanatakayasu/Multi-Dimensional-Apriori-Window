#!/usr/bin/env python3
"""Generate ICCDE figures or correct labels in archived AROB figures.

With no mode selected, regenerate historical illustrations into archive/assets/.

Run from any directory:
    python3 tools/scripts/gen_figs.py

The method illustrations are constructed examples, not measurements. Their
counts are computed directly from baskets, independently of the miner.
Measurement figure options instead read completed experimental reports.

Use --arob-labels to correct terminology in the existing AROB PDFs without
regenerating experimental values. This option additionally requires PyMuPDF.
Use --iccde-stride for the ordinary stride and lagged postings illustrations.
Use --iccde-ex23-report for EX-2/EX-3 measurement figures (Japanese by default).
Use --iccde-ex1-report for audited EX-1 F1/Jaccard and cost assets (Japanese by default).
Use --iccde-ex4-report to render audited CASAS case figures (Japanese by default).
Use --wssit-report to audit saved batch trials and prepare Japanese WSSIT assets.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, Rectangle


BLUE = "#245780"
TEAL = "#217567"
PALE = "#e8f0f5"
GRAY = "#b3bac1"
INK = "#252c32"


def components(points: list[int]) -> list[list[int]]:
    result: list[list[int]] = []
    for point in points:
        if result and point == result[-1][1] + 1:
            result[-1][1] = point
        else:
            result.append([point, point])
    return result


def ordinary_counts(baskets, items, span):
    return [
        sum(items <= baskets[t] for t in range(s, min(s + span + 1, len(baskets))))
        for s in range(len(baskets))
    ]


def directed_counts(baskets, left, right, span, lag):
    """Directly check every antecedent and possible consequent in each window."""
    return [
        sum(
            left <= baskets[t]
            and any(
                lag[0] <= u - t <= lag[1] and right <= baskets[u]
                for u in range(s, min(s + span + 1, len(baskets)))
            )
            for t in range(s, min(s + span + 1, len(baskets)))
        )
        for s in range(len(baskets))
    ]


def checked_contributions(baskets, left, right, span, lag):
    contributions = []
    for t, basket in enumerate(baskets):
        if not left <= basket:
            continue
        matches = [
            u for u, consequent in enumerate(baskets)
            if lag[0] <= u - t <= lag[1] and right <= consequent
        ]
        if matches and matches[0] - t <= span:
            contributions.append({
                "antecedent": t,
                "earliest_consequent": matches[0],
                "interval": [max(0, matches[0] - span), t],
            })
    expected = directed_counts(baskets, left, right, span, lag)
    recovered = [
        sum(row["interval"][0] <= s <= row["interval"][1] for row in contributions)
        for s in range(len(baskets))
    ]
    assert recovered == expected, (expected, recovered)
    return contributions


def save(fig, output, name):
    fig.savefig(output / f"{name}.pdf", bbox_inches="tight", pad_inches=0.04)
    fig.savefig(output / f"{name}.png", dpi=200, bbox_inches="tight", pad_inches=0.04)
    plt.close(fig)


def support_figure(output):
    baskets = [set(), set(), {"A"}, {"A"}, {"B"}, set(), {"B"}]
    span, threshold, lag = 3, 2, (1, 3)
    counts = directed_counts(baskets, {"A"}, {"B"}, span, lag)
    starts = [s for s, count in enumerate(counts) if count >= threshold]
    assert counts == [0, 2, 2, 1, 0, 0, 0]
    assert components(starts) == [[1, 2]]
    contributions = checked_contributions(baskets, {"A"}, {"B"}, span, lag)
    matches = [
        (t, u) for t in range(len(baskets)) for u in range(len(baskets))
        if {"A"} <= baskets[t] and {"B"} <= baskets[u]
        and lag[0] <= u - t <= lag[1]
    ]

    fig, (top, bottom) = plt.subplots(
        2, 1, figsize=(6.25, 3.15), gridspec_kw={"height_ratios": [1.25, 1]},
        layout="constrained",
    )
    top.set_title("(a) Event times and valid temporal matches", loc="left", fontsize=11)
    top.add_patch(Rectangle((0.62, -0.28), 3.76, 0.56, facecolor=PALE,
                            edgecolor=BLUE, linewidth=1))
    top.axhline(0, color=GRAY, linewidth=0.8, zorder=0)
    for t, basket in enumerate(baskets):
        label = r"$\varnothing$" if not basket else "$" + ",".join(sorted(basket)) + "$"
        top.text(t, 0, label, ha="center", va="center", fontsize=12,
                 bbox={"facecolor": "white", "edgecolor": "none", "pad": 1.5})
        top.text(t, -0.47, str(t), ha="center", va="center", fontsize=10)
    for (t, u), curvature in zip(matches, [-0.55, -0.65, -0.37]):
        top.add_patch(FancyArrowPatch(
            (t, 0.18), (u, 0.18), arrowstyle="-|>", mutation_scale=10,
            connectionstyle=f"arc3,rad={curvature}", color=INK, linewidth=1,
        ))
    top.text(1.85, -0.76, "Window [1, 4]: support = 2", color=BLUE,
             ha="center", va="center", fontsize=10)
    top.text(6.25, -0.47, "$t$", ha="left", va="center")
    top.set(xlim=(-0.55, 6.55), ylim=(-0.93, 1.24))
    top.axis("off")

    bottom.set_title("(b) Support at each window start", loc="left", fontsize=11)
    bottom.bar(range(len(baskets)), counts, width=0.58,
               color=[BLUE if s in starts else GRAY for s in range(len(baskets))])
    bottom.axhline(threshold, linestyle=(0, (4, 3)), color=INK, linewidth=0.9)
    bottom.text(6.35, threshold + 0.08, r"$\theta=2$", ha="right", va="bottom", fontsize=10)
    bottom.set(xlim=(-0.55, 6.55), ylim=(0, 2.85), xticks=range(len(baskets)),
               yticks=[0, 1, 2], xlabel="Window start $s$", ylabel="$f_P(s)$")
    bottom.tick_params(labelsize=10)
    bottom.spines[["top", "right"]].set_visible(False)
    save(fig, output, "pair_support")
    return {
        "baskets": [sorted(b) for b in baskets], "W": span, "theta": threshold,
        "lag": list(lag), "support": counts, "dense_starts": components(starts),
        "coverage": [[1, 5]], "valid_matches": matches, "contributions": contributions,
    }


def interval_row(ax, y, ranges, color, label, faded=False):
    ax.text(-0.75, y, label, ha="right", va="center", fontsize=11)
    for a, b in ranges:
        ax.plot([a, b], [y, y], color=color, linewidth=5, alpha=0.5 if faded else 0.9,
                solid_capstyle="round", zorder=2)
        ax.scatter(range(a, b + 1), [y] * (b - a + 1), s=21, color=color, zorder=3)


def decorate_ranges(ax, title, ticks, low, high):
    ax.set_title(title, loc="left", fontsize=11, pad=10)
    ax.set(xlim=(-0.45, 8.5), ylim=(low, high), xticks=ticks, yticks=[])
    ax.xaxis.tick_top()
    ax.tick_params(axis="x", labelsize=10, length=0)
    ax.grid(axis="x", color="#e4e6e8", linewidth=0.6)
    for spine in ax.spines.values():
        spine.set_visible(False)


def pruning_figure(output):
    baskets = [{"A", "B"}, {"A"}, {"B"}, {"C"}, set(), set(), {"A", "B"}, {"A", "B"}, {"C"}]
    span, threshold, lag = 4, 2, (1, 3)
    dense = lambda values: [s for s, count in enumerate(values) if count >= threshold]
    ordinary = dense(ordinary_counts(baskets, {"A", "B"}, span))
    parent_a = dense(directed_counts(baskets, {"A"}, {"C"}, span, lag))
    parent_b = dense(directed_counts(baskets, {"B"}, {"C"}, span, lag))
    allowed = sorted(set(ordinary) & set(parent_a) & set(parent_b))
    counts = directed_counts(baskets, {"A", "B"}, {"C"}, span, lag)
    result = dense(counts)
    contributions = checked_contributions(baskets, {"A", "B"}, {"C"}, span, lag)
    assert ordinary == [3, 4, 5, 6]
    assert parent_a == parent_b == [0, 4, 5, 6]
    assert allowed == result == [4, 5, 6]
    assert [x["interval"] for x in contributions] == [[0, 0], [4, 6], [4, 7]]

    fig, (top, bottom) = plt.subplots(
        2, 1, figsize=(6.25, 3.95), layout="constrained",
        gridspec_kw={"height_ratios": [1, 1]},
    )
    decorate_ranges(top, "(a) Intersect dense-start sets (coordinate $s$)", range(9), -0.55, 3.6)
    rows = [
        (3, ordinary, BLUE, r"$\mathcal{D}_{\{A,B\}}$"),
        (2, parent_a, BLUE, r"$\mathcal{D}_{\{A\}\to\{C\}}$"),
        (1, parent_b, BLUE, r"$\mathcal{D}_{\{B\}\to\{C\}}$"),
        (0, allowed, TEAL, r"$R_P$"),
    ]
    for y, points, color, label in rows:
        interval_row(top, y, components(points), color, label)

    decorate_ranges(bottom, "(b) Clip contributions to $R_P$ and sweep", range(9), -0.5, 3.6)
    for row, y in zip(contributions, [3, 2, 1]):
        a, b = row["interval"]
        label = f"$J_P({row['antecedent']})$"
        interval_row(bottom, y, [[a, b]], GRAY, label, faded=True)
        clipped = sorted(set(range(a, b + 1)) & set(allowed))
        for ca, cb in components(clipped):
            bottom.plot([ca, cb], [y, y], color=BLUE, linewidth=5,
                        solid_capstyle="round", zorder=4)
            bottom.scatter(range(ca, cb + 1), [y] * (cb - ca + 1), s=21, color=BLUE, zorder=5)
    interval_row(bottom, 0, components(result), TEAL, r"$\mathcal{D}_P$")
    bottom.set_xlabel("Window start $s$; pale portions are removed by pruning", fontsize=10, labelpad=4)
    save(fig, output, "pruning_sweep")
    return {
        "baskets": [sorted(b) for b in baskets], "W": span, "theta": threshold,
        "lag": list(lag), "ordinary_antecedent": components(ordinary),
        "parent_A_to_C": components(parent_a), "parent_B_to_C": components(parent_b),
        "candidate_ranges": components(allowed), "support": counts,
        "dense_starts": components(result), "coverage": [[4, 10]],
        "contributions": contributions,
    }


def main():
    root = Path(__file__).resolve().parents[2]
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path)
    parser.add_argument("--wssit-report", type=Path,
                        help="Audit completed batch measurements and generate Japanese WSSIT figures/tables")
    parser.add_argument("--iccde-stride", action="store_true",
                        help="Generate ordinary stride and lagged postings illustrations in Japanese assets only")
    parser.add_argument("--iccde-ordinary-en", action="store_true",
                        help="Generate the English ordinary stride illustration")
    parser.add_argument("--iccde-ordinary-jpn", action="store_true",
                        help="Generate only the current Japanese ordinary stride illustration")
    parser.add_argument("--iccde-antecedent", action="store_true",
                        help="Regenerate the legacy antecedent-window illustration (no longer in the manuscript)")
    parser.add_argument("--arob-labels", action="store_true",
                        help="Correct labels only in the archived AROB figures")
    parser.add_argument("--arob-report", type=Path,
                        help="Regenerate AROB measurement figures from a fresh report.json")
    parser.add_argument("--iccde-ex23-report", type=Path,
                        help="Generate EX-2 ablation and EX-3 sequence-length figures from a completed report")
    parser.add_argument("--iccde-ex23-config", type=Path,
                        help="Select EX-2/EX-3 conditions (supports an EX-3-only run)")
    parser.add_argument("--iccde-ex1-report", type=Path,
                        help="Generate EX-1 heatmap and cost table from an audited report")
    parser.add_argument("--iccde-ex1-lag-range", type=int, nargs=2, metavar=("MIN", "MAX"),
                        help="Show one lag range from an accuracy-only EX-1 report in side-by-side panels")
    parser.add_argument("--iccde-ex1-profiles", nargs="+",
                        help="Select occurrence profiles from an accuracy-only EX-1 report")
    parser.add_argument("--iccde-ex4-report", type=Path,
                        help="Generate audited EX-4 case figures from frozen inputs")
    parser.add_argument("--language", choices=("jpn", "eng"),
                        help="Language for ICCDE measurement figures (default: jpn)")
    args = parser.parse_args()
    if args.wssit_report:
        if any((args.iccde_ex1_report, args.iccde_ex23_report, args.iccde_ex4_report,
                args.iccde_ex23_config, args.iccde_ex1_lag_range, args.iccde_ex1_profiles,
                args.iccde_stride, args.iccde_antecedent, args.iccde_ordinary_en,
                args.iccde_ordinary_jpn, args.arob_report, args.arob_labels, args.language)):
            parser.error("--wssit-report must be used without other figure modes")
        from wssit_figs import generate

        generate(args.wssit_report, args.output_dir or root / "paper/4_WSSIT2027/jpn/fig")
        return
    if args.iccde_ex23_config and not args.iccde_ex23_report:
        parser.error("--iccde-ex23-config requires --iccde-ex23-report")
    if args.iccde_ex1_lag_range and not args.iccde_ex1_report:
        parser.error("--iccde-ex1-lag-range requires --iccde-ex1-report")
    if args.iccde_ex1_profiles and not args.iccde_ex1_report:
        parser.error("--iccde-ex1-profiles requires --iccde-ex1-report")
    if args.iccde_ex1_report:
        if any((args.iccde_ex23_report, args.iccde_ex4_report, args.iccde_stride,
                args.iccde_antecedent, args.iccde_ordinary_en, args.iccde_ordinary_jpn,
                args.arob_report, args.arob_labels)):
            parser.error("choose only --iccde-ex1-report for EX-1 assets")
        from iccde_ex1_figs import generate

        language = args.language or "jpn"
        generate(args.iccde_ex1_report, args.output_dir or root / "paper/3_ICCDE2027" / language / "fig",
                 lag_range=args.iccde_ex1_lag_range, profiles=args.iccde_ex1_profiles, language=language)
        return
    if args.language and not (args.iccde_ex23_report or args.iccde_ex4_report):
        parser.error("--language requires --iccde-ex23-report or --iccde-ex4-report")
    if args.iccde_ex4_report:
        if any((args.iccde_ex23_report, args.iccde_stride, args.iccde_antecedent,
                args.iccde_ordinary_en, args.iccde_ordinary_jpn, args.arob_report, args.arob_labels)):
            parser.error("choose only --iccde-ex4-report for CASAS assets")
        from iccde_ex4_figs import export

        language = args.language or "jpn"
        export(args.iccde_ex4_report, args.output_dir or root / "paper/3_ICCDE2027/archive/assets" / language / "fig",
               language=language)
        return
    if args.iccde_ex23_report:
        if any((args.iccde_stride, args.iccde_antecedent, args.iccde_ordinary_en,
                args.iccde_ordinary_jpn, args.arob_report, args.arob_labels)):
            parser.error("choose only --iccde-ex23-report for measurement figures")
        from iccde_ex23_figs import generate

        language = args.language or "jpn"
        generate(args.iccde_ex23_report, args.output_dir or root / "paper/3_ICCDE2027" / language / "fig",
                 args.iccde_ex23_config or root / "experiments/configs/iccde2027_ex23_paper.json",
                 language=language)
        return
    if sum((args.iccde_stride, args.iccde_antecedent, args.iccde_ordinary_en, args.iccde_ordinary_jpn)) > 1:
        parser.error("choose one ICCDE figure mode")
    if (args.iccde_stride or args.iccde_antecedent or args.iccde_ordinary_en or args.iccde_ordinary_jpn) and (args.arob_report or args.arob_labels):
        parser.error("ICCDE and AROB figure modes are separate")
    if args.arob_report:
        if args.arob_labels:
            parser.error("choose either --arob-report or --arob-labels")
        arob_measurement_figures(args.arob_report, root / "paper/2_AROB2027/jpn/fig")
        return
    if args.arob_labels:
        correct_arob_labels(root / "paper/2_AROB2027/jpn/fig")
        return
    language = "jpn" if args.iccde_stride or args.iccde_antecedent or args.iccde_ordinary_jpn else "eng"
    asset_root = root / "paper/3_ICCDE2027"
    if not (args.iccde_ordinary_en or args.iccde_ordinary_jpn):
        asset_root /= "archive/assets"
    output = args.output_dir or asset_root / language / "fig"
    output.mkdir(parents=True, exist_ok=True)
    plt.rcParams.update({
        "font.family": "serif", "font.serif": ["DejaVu Serif"],
        "mathtext.fontset": "stix", "font.size": 11,
        "pdf.fonttype": 42, "ps.fonttype": 42, "text.color": INK,
        "axes.labelcolor": INK, "xtick.color": INK, "ytick.color": INK,
    })
    if args.iccde_ordinary_en:
        with plt.rc_context({"font.family": "sans-serif", "font.sans-serif": ["DejaVu Sans"]}):
            record = iccde_stride_figures(output, language="eng")
        (output / "ordinary_stride_example.json").write_text(json.dumps(record, indent=2) + "\n")
        print(f"Generated and checked English ordinary stride illustration in {output}")
        return
    if args.iccde_stride or args.iccde_ordinary_jpn:
        # Use glyph outlines for the Japanese labels; the Hiragino collection's
        # Type 42 PDF mapping does not render correctly in common PDF viewers.
        with plt.rc_context({"font.family": "sans-serif", "pdf.fonttype": 3,
                             "font.sans-serif": ["YuGothic", "DejaVu Sans"]}):
            record = iccde_stride_figures(output, ordinary_only=args.iccde_ordinary_jpn)
        record_name = "ordinary_stride_example.json" if args.iccde_ordinary_jpn else "stride_examples.json"
        (output / record_name).write_text(
            json.dumps(record, ensure_ascii=False, indent=2) + "\n")
        print(f"Generated and directly checked Japanese illustrations in {output}")
        return
    if args.iccde_antecedent:
        record = antecedent_stride_figure(output)
        (output / "antecedent_example.json").write_text(json.dumps(record, indent=2) + "\n")
        print(f"Generated and checked antecedent-window illustration in {output}")
        return
    records = {"pair_support": support_figure(output), "pruning_sweep": pruning_figure(output)}
    (output / "example_data.json").write_text(json.dumps(records, indent=2) + "\n")
    print(f"Generated two figures (PDF and PNG) and checked example data in {output}")


def _stride_window_row(ax, times, start, width, y, color, title):
    """Draw one evaluated window with inclusive endpoints and a repeated timeline."""
    ax.add_patch(Rectangle((start - .13, y - .18), width + .26, .36,
                           facecolor=PALE, edgecolor=color, linewidth=1.5, zorder=1))
    ax.annotate("", xy=(9.45, y), xytext=(-.25, y),
                arrowprops={"arrowstyle": "->", "color": GRAY, "lw": .8}, zorder=0)
    for t in range(10):
        ax.plot([t, t], [y - .04, y + .04], color=GRAY, lw=.7, zorder=2)
        ax.text(t, y - .27, str(t), ha="center", va="center", fontsize=8)
    ax.scatter(times, [y] * len(times), s=25, color=INK, zorder=3)
    count = sum(start <= t <= start + width for t in times)
    label = title + rf": $s={start},\;[{start},{start + width}],\;c={count}$"
    ax.text(-.2, y + .36, label, color=color, ha="left", va="center", fontsize=9)


def _stride_case(ax, times, dense, panel, language="jpn"):
    """Two AROB-style windows, separated vertically to keep their counts readable."""
    start, next_start = (0, 3) if dense else (3, 5)
    case = r"密集時: $c=3\geq\theta$" if dense else r"非密集時: $c=1<\theta$"
    if language == "eng":
        case = r"Dense: $c=3\geq\theta$" if dense else r"Non-dense: $c=1<\theta$"
    ax.set_title(f"({panel}) {case}", loc="left", fontsize=10.5, pad=9)
    _stride_window_row(ax, times, start, 3, 1.3, BLUE, "Evaluate" if language == "eng" else "評価")
    _stride_window_row(ax, times, next_start, 3, 0, BLUE,
                       "Re-evaluate" if language == "eng" else "再評価")
    ax.annotate("", xy=(next_start, .77), xytext=(start, .77),
                arrowprops={"arrowstyle": "->", "color": INK, "lw": 1.4})
    skip = r"$s=1,2$ を省略" if dense else r"$s=4$ を省略"
    if language == "eng":
        skip = r"Skip $s=1,2$" if dense else r"Skip $s=4$"
    ax.text(next_start + .3, .77, skip, ha="left", va="center", fontsize=9)
    message = (r"密集開始点 $[0,2]$ を記録" if dense
               else r"$8-W=5$ で再判定（ここでは $c=1$）")
    if language == "eng":
        message = (r"Record dense starts $[0,2]$" if dense
                   else r"Re-evaluate at $8-W=5$ (still $c=1$)")
    ax.text(4.5, -.73, message, ha="center", va="center", fontsize=9)
    ax.set(xlim=(-.4, 9.6), ylim=(-.98, 1.95))
    ax.axis("off")


def iccde_stride_figures(output, language="jpn", ordinary_only=False):
    """Two constructed, directly checked examples; no mining or timing runs."""
    times = [1, 2, 3, 8]
    width, threshold, length = 3, 2, 10
    support = [sum(s <= t <= s + width for t in times) for s in range(length)]
    dense_starts = components([s for s, count in enumerate(support) if count >= threshold])
    assert dense_starts == [[0, 2]] and support[0] == 3
    assert all(support[s] >= threshold for s in [0, 1, 2])
    assert support[3] == 1 and support[4] < threshold and support[5] == 1

    fig, axes = plt.subplots(1, 2, figsize=(7.6, 2.55))
    fig.subplots_adjust(left=.025, right=.985, top=.85,
                        bottom=.07, wspace=.16)
    _stride_case(axes[0], times, True, "a", language)
    _stride_case(axes[1], times, False, "b", language)
    save(fig, output, "ordinary_stride")
    if language == "eng" or ordinary_only:
        return {"example_kind": "constructed illustration; not an experiment",
                "W": width, "theta": threshold, "postings": times,
                "support": support, "dense_start_ranges": dense_starts,
                "dense_skip": [0, 3], "non_dense_skip": [3, 5],
                "non_dense_destination_support": support[5]}

    # User-specified AABA-- example, with A above and B below one time axis.
    # The coloured band is the consequent lag-search range, not an observation window.
    sequence = ["A", "A", "B", "A", "-", "-"]
    left = [t for t, item in enumerate(sequence, 1) if item == "A"]
    right = [t for t, item in enumerate(sequence, 1) if item == "B"]
    lag = (1, 2)
    matches = {t: [u for u in right if lag[0] <= u - t <= lag[1]] for t in left}
    qualifying = [t for t in left if matches[t]]
    assert left == [1, 2, 4] and right == [3]
    assert matches == {1: [3], 2: [3], 4: []} and qualifying == [1, 2]
    checks = [{"antecedent": t, "lag_search_range": [t + lag[0], t + lag[1]],
               "matching_consequents": matches[t], "keep": bool(matches[t])}
              for t in left]
    assert [row["lag_search_range"] for row in checks] == [[2, 3], [3, 4], [5, 6]]

    # One number line is sufficient: demonstrate the search from t=1 explicitly,
    # and mark the retained/excluded A occurrences on the same line.
    fig, ax = plt.subplots(figsize=(7.6, 2.6))
    fig.subplots_adjust(left=.025, right=.985, top=.92, bottom=.20)
    fig.suptitle("ラグ条件：Aの1〜2時刻後にBがあるか調べる", y=.995, fontsize=12)
    ax.set(xlim=(.35, 6.8), ylim=(-1.37, 1.55))
    ax.axis("off")
    ax.annotate("", xy=(6.35, 0), xytext=(.75, 0),
                arrowprops={"arrowstyle": "->", "color": INK, "lw": .9})
    ax.text(6.42, 0, "時刻", ha="left", va="center", fontsize=9)
    for tick in range(1, 7):
        ax.plot([tick, tick], [-.07, .07], color=INK, lw=.8)
        ax.text(tick, -.23, str(tick), ha="center", va="center", fontsize=10)
    for a in left:
        keep = bool(matches[a])
        color = BLUE if keep else GRAY
        ax.plot([a, a], [.09, .49], color=color, lw=1)
        ax.text(a, .7, "A", color="white" if keep else INK,
                ha="center", va="center", fontsize=12,
                bbox={"boxstyle": "circle,pad=.18", "facecolor": color,
                      "edgecolor": color})
        ax.text(a, .27, "残す" if keep else "除く", color=BLUE if keep else INK,
                ha="center", va="center", fontsize=9,
                bbox={"facecolor": "white", "edgecolor": "none", "pad": .5})
    for b in right:
        ax.plot([b, b], [-.34, -.51], color=TEAL, lw=1)
        ax.text(b, -.73, "B", color=TEAL, ha="center", va="center", fontsize=12)
    focus = checks[0]
    lo, hi = focus["lag_search_range"]
    mid = (lo + hi) / 2
    ax.add_patch(Rectangle((lo - .18, -.98), hi - lo + .36, .48,
                            facecolor="#fff0cf", edgecolor="#b97815", lw=1, zorder=0))
    ax.plot([focus["antecedent"], focus["antecedent"], mid], [.96, 1.32, 1.32],
            color=BLUE, lw=1)
    ax.annotate("", xy=(mid, -.47), xytext=(mid, 1.32),
                arrowprops={"arrowstyle": "->", "color": BLUE, "lw": 1})
    ax.text(mid, -1.24, f"時刻1のAからBを探す範囲：{lo}〜{hi}", color="#87570f",
            ha="center", va="center", fontsize=10)
    ax.text(4.85, -.73, "Bがあるので、時刻1を残す", color=BLUE,
            ha="center", va="center", fontsize=11)
    result = ",".join(map(str, qualifying))
    fig.text(.5, .05, rf"残したAの出現位置列：$L_P=({result})$",
             ha="center", va="center", fontsize=12,
             bbox={"facecolor": PALE, "edgecolor": "none", "pad": 6})
    save(fig, output, "lagged_postings")
    return {
        "semantics": "antecedent-window-v2",
        "example_kind": "constructed illustrations; not experiments",
        "visual_reference": "paper/2_AROB2027/jpn/fig/scan_stride.tex (ordinary figure)",
        "ordinary_example": {
            "W": width, "theta": threshold, "postings": times,
            "support": support, "dense_start_ranges": dense_starts,
            "coverage": [[a, b + width] for a, b in dense_starts],
            "shown_transitions": [
                {"start": 0, "support": 3, "dense_through": 2, "next_start": 3,
                 "skipped_starts": [1, 2]},
                {"start": 3, "support": 1, "next_required_occurrence": 8,
                 "next_start": 5, "next_support": 1, "skipped_starts": [4]},
            ],
        },
        "lagged_example": {
            "shown_times": list(range(1, 7)), "sequence": sequence,
            "left": left, "right": right, "G": list(lag),
            "matches": matches, "qualifying_antecedents": qualifying,
            "checks": checks, "displayed_search_antecedent": 1,
            "displayed_search_range": [2, 3], "number_lines": 1,
        },
        "figure_roles": {
            "ordinary_stride": "Dense and non-dense window moves",
            "lagged_postings": "One number line: A above, B below; show the search from time 1 over [2,3] and mark all A outcomes",
        },
    }


def antecedent_stride_figure(output):
    """Constructed example; direct raw-window counts, no mining or timing run."""
    left, right = [10, 12, 14, 16, 18, 23], [20, 22]
    width, threshold, lag = 8, 3, (2, 10)
    times = [t for t in left if any(lag[0] <= u - t <= lag[1] for u in right)]
    support = [sum(s <= t <= s + width and
                   any(lag[0] <= u - t <= lag[1] for u in right)
                   for t in left) for s in range(24)]
    dense = components([s for s, c in enumerate(support) if c >= threshold])
    assert times == [10, 12, 14, 16, 18] and dense == [[6, 14]]
    assert support == [sum(s <= t <= s + width for t in times) for s in range(24)]
    fig, (top, bottom) = plt.subplots(2, 1, figsize=(7.0, 3.9), layout="constrained")
    top.add_patch(Rectangle((10, -.25), 8, 1.5, color=PALE, zorder=0))
    for t in times:
        top.annotate("", xy=(20, .05), xytext=(t, .95),
                     arrowprops={"arrowstyle": "->", "color": GRAY, "lw": .8})
    top.scatter(times, [1] * len(times), color=BLUE, zorder=3)
    top.scatter([23], [1], color=GRAY, marker="x", zorder=3)
    top.scatter(right, [0] * len(right), color=TEAL, marker="s", zorder=3)
    top.text(14, 1.45, r"$[s,s+W]=[10,18]$", ha="center", fontsize=10)
    top.text(20.8, 1.45, r"$G=[2,10]$", ha="center", fontsize=10)
    top.set(xlim=(8.5, 24), ylim=(-.4, 1.9), yticks=[0, 1], yticklabels=["B", "A"],
            xticks=[10, 12, 14, 16, 18, 20, 22, 23], xlabel=r"$t$")
    top.spines[["top", "right", "left"]].set_visible(False)
    bottom.step(range(24), support, where="post", color=BLUE, lw=1.6)
    bottom.axhline(threshold, color=GRAY, linestyle="--", lw=1)
    bottom.text(23, 3.15, r"$\theta=3$", ha="right", fontsize=10)
    bottom.axvspan(6, 14, color=PALE, zorder=0)
    bottom.annotate("", xy=(14, 5.75), xytext=(10, 5.75),
                    arrowprops={"arrowstyle": "|-|", "color": TEAL, "lw": 1.5})
    bottom.text(12, 6, r"$s=10\;\longrightarrow\;v=14$", ha="center", fontsize=10)
    bottom.set(xlim=(0, 23.5), ylim=(-.2, 6.8), xticks=[0, 6, 10, 14, 18, 23],
               yticks=[0, 1, 2, 3, 4, 5], xlabel=r"$s$", ylabel=r"$f_{A\rightarrow B}(s)$")
    bottom.spines[["top", "right"]].set_visible(False)
    save(fig, output, "antecedent_stride")
    return {"semantics": "antecedent-window-v2", "left": left, "right": right,
            "window_span": width, "threshold": threshold, "lag": lag,
            "qualifying_antecedents": times, "support": support, "dense_starts": dense,
            "example_kind": "constructed illustration; not an experiment"}


def correct_arob_labels(directory):
    """Preserve the archived plots and tick values; replace terminology only."""
    import re
    import pymupdf

    font_path = Path(matplotlib.get_data_path()) / "fonts/ttf/DejaVuSerif.ttf"
    font = pymupdf.Font(fontfile=str(font_path))
    edits = [
        ("ex1_h_vs_time.pdf", "Scan frequency", "Scan interval Δ"),
        ("ex2_scalability_N.pdf", "|I|", "N"),
        ("ex3_speedup.pdf", "Stride+", "Full"),
    ]
    for filename, old, new in edits:
        path = directory / filename
        with pymupdf.open(path) as doc:
            page = doc[0]
            before = page.get_text()
            if old not in before:
                assert new in before, f"Unexpected labels in {path}"
                print(f"Labels already corrected: {path}")
                continue
            spans = [span for block in page.get_text("dict")["blocks"]
                     for line in block.get("lines", []) for span in line["spans"]]
            if filename.startswith("ex1"):
                selected = [s for s in spans if old in s["text"] or s["text"] == "∆"]
            elif filename.startswith("ex2"):
                selected = [s for s in spans if s["text"] == old]
            else:
                selected = [s for s in spans if s["text"] in ("Stride+", "Pruning")]
            assert len(selected) == (1 if filename.startswith("ex2") else 2), (filename, selected)
            rect = pymupdf.Rect(selected[0]["bbox"])
            for span in selected[1:]:
                rect.include_rect(span["bbox"])
            # Tighten to glyph height: avoid adjacent tick labels' font boxes.
            if filename.startswith("ex1"):
                rect.y0 += 1.2
            page.add_redact_annot(rect, fill=(1, 1, 1))
            page.apply_redactions(images=0, graphics=0)
            page.insert_font(fontname="AuditSerif", fontfile=str(font_path))
            size = 8 if filename.startswith("ex3") else 10
            width = font.text_length(new, fontsize=size)
            if not filename.startswith("ex3"):
                point = pymupdf.Point((rect.x0 + rect.x1 - width) / 2,
                                       selected[0]["origin"][1])
                page.insert_text(point, new, fontsize=size, fontname="AuditSerif")
            else:
                point = pymupdf.Point(rect.x1 - width, rect.y0 + 13)
                page.insert_text(point, new, fontsize=size, fontname="AuditSerif",
                                 morph=(point, pymupdf.Matrix(30)))
            after = page.get_text()
            assert re.findall(r"\d+(?:[.,]\d+)*", before) == re.findall(r"\d+(?:[.,]\d+)*", after)
            assert old not in after and new in after
            output_bytes = doc.tobytes(garbage=4, deflate=True)
        path.write_bytes(output_bytes)
        print(f"Corrected labels, retained plot values: {path}")


def arob_measurement_figures(report_path, output):
    """Plot measured means and sample standard deviations; no historical values."""
    report = json.loads(report_path.read_text())
    if report["status"] != "completed":
        raise ValueError("A completed measurement report is required")
    rows = report["conditions"]
    output.mkdir(parents=True, exist_ok=True)
    plt.rcParams.update({"font.family": "serif", "font.serif": ["DejaVu Serif"],
                         "font.size": 9, "pdf.fonttype": 42, "mathtext.fontset": "stix"})

    def finish(fig, name):
        save(fig, output, name)

    stream = sorted((r for r in rows if r["stage"] == "EX-1" and
                     r["worker"]["mode"] == "stream"), key=lambda r: r["value"])
    batch = next(r for r in rows if r["id"] == "ex1-batch")
    fig, ax = plt.subplots(figsize=(3.5, 2.0), layout="constrained")
    ax.bar(range(len(stream)), [r["mean_ms"] for r in stream],
           yerr=[r["stdev_ms"] for r in stream], color=BLUE, capsize=2,
           error_kw={"elinewidth": 0.8})
    ax.axhline(batch["mean_ms"], color=INK, linestyle="--", linewidth=0.8, label="Batch mean")
    ax.set(yscale="log", ylabel="Runtime (ms)", xlabel=r"Scan interval $\Delta$",
           xticks=range(len(stream)), xticklabels=[f'{r["value"]:,}' for r in stream])
    ax.tick_params(labelsize=8)
    ax.legend(frameon=False, fontsize=7)
    ax.spines[["top", "right"]].set_visible(False)
    finish(fig, "ex1_h_vs_time")

    for axis in ["T", "N"]:
        data = sorted((r for r in rows if r["stage"] == "EX-2" and r["axis"] == axis),
                      key=lambda r: r["value"])
        fig, ax = plt.subplots(figsize=(3.5, 2.0), layout="constrained")
        x = list(range(len(data)))
        ax.bar(x, [r["mean_ms"] for r in data], yerr=[r["stdev_ms"] for r in data],
               color=BLUE, width=0.52, capsize=2, label="Runtime", error_kw={"elinewidth": 0.8})
        memory = ax.twinx()
        memory.errorbar(x, [r["mean_rss_bytes"] / 2**20 for r in data],
                        yerr=[r["stdev_rss_bytes"] / 2**20 for r in data],
                        color=TEAL, marker="o", markersize=3, linewidth=1, capsize=2, label="RSS")
        labels = [rf'$10^{{{len(str(r["value"])) - 1}}}$' if axis == "T" else str(r["value"])
                  for r in data]
        ax.set(yscale="log", ylabel="Runtime (ms)", xlabel=f'${axis}$', xticks=x, xticklabels=labels)
        memory.set(yscale="log" if axis == "T" else "linear", ylabel="Peak RSS (MiB)")
        ax.tick_params(labelsize=8)
        memory.tick_params(labelsize=8)
        ax.spines["top"].set_visible(False)
        memory.spines["top"].set_visible(False)
        handles_a, labels_a = ax.get_legend_handles_labels()
        handles_b, labels_b = memory.get_legend_handles_labels()
        ax.legend(handles_a + handles_b, labels_a + labels_b, frameon=False, fontsize=7, loc="upper left")
        finish(fig, f"ex2_scalability_{axis}")

    variants = ["Naive", "Stride-only", "Pruning-only", "Full"]
    ablation = {r["worker"]["variant"]: r for r in rows if r["stage"] == "EX-3"}
    data = [ablation[v] for v in variants]
    baseline = ablation["Naive"]["mean_ms"]
    fig, ax = plt.subplots(figsize=(3.5, 2.1), layout="constrained")
    ax.bar(variants, [r["mean_ms"] for r in data], yerr=[r["stdev_ms"] for r in data],
           color=[GRAY, BLUE, BLUE, TEAL], capsize=2, error_kw={"elinewidth": 0.8})
    for i, row in enumerate(data):
        ax.text(i, (row["mean_ms"] + row["stdev_ms"]) * 1.17,
                f'{baseline / row["mean_ms"]:.1f}×', ha="center", fontsize=8)
    ax.set(yscale="log", ylabel="Runtime (ms)", ylim=(10, baseline * 2.5))
    ax.tick_params(axis="x", labelsize=8)
    ax.spines[["top", "right"]].set_visible(False)
    finish(fig, "ex3_speedup")
    manifest = {"run_id": report["run_id"], "report": str(report_path),
                "repetitions": report["repetitions"], "error_bars": "sample standard deviation",
                "figures": ["ex1_h_vs_time", "ex2_scalability_T", "ex2_scalability_N", "ex3_speedup"]}
    (output / "measurement_source.json").write_text(json.dumps(manifest, indent=2) + "\n")
    print(f"Generated four AROB measurement figures from {report['run_id']}")


if __name__ == "__main__":
    main()
