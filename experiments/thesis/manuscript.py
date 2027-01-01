"""Render the multidimensional thesis layout from an archived report.

No mining, registry update, or modification of the archived A--E report occurs.
Main A uses A2, main B uses B, main C uses E; A1 and C become supplements.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from experiments.common import digest
from experiments.thesis.report_tables import DISPLAY_METHODS, latex_tables, number

ROOT = Path(__file__).resolve().parents[2]


def accuracy_view(report, multidimensional):
    def selected(row):
        return row["family"].startswith("A2_") if multidimensional else row["family"] == "A1"

    return dict(report, A=dict(report["A"], **{
        key: [row for row in report["A"][key] if selected(row)]
        for key in ("cases", "aggregates")
    }))


def accuracy_figure(aggregates, target, multidimensional):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import numpy as np

    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9,
                         "pdf.fonttype": 42, "axes.titlesize": 9})
    families = list(dict.fromkeys(row["family"] for row in aggregates))
    methods = list(dict.fromkeys(row["method"] for row in aggregates))
    height = 7.0 if multidimensional else 4.4
    fig, axes = plt.subplots(2, 1, figsize=(6.4, height), layout="constrained")
    for axis, metric, title in zip(axes, ("pattern_f1", "region_jaccard"),
                                   ("Best pattern F1", "Best region Jaccard")):
        matrix = np.full((len(methods), len(families)), np.nan)
        for row in aggregates:
            y, x = methods.index(row["method"]), families.index(row["family"])
            if row[metric]["mean"] is not None:
                matrix[y, x] = row[metric]["mean"]
                axis.text(x, y, f"{number(matrix[y, x])}\n{row[metric]['n']}/{row['expected_conditions']}",
                          ha="center", va="center", fontsize=8, linespacing=1.0,
                          color="white" if matrix[y, x] > .6 else "black")
        cmap = plt.get_cmap("YlGnBu").copy()
        cmap.set_bad("#e5e5e5")
        plotted = axis.imshow(np.ma.masked_invalid(matrix), vmin=0, vmax=1,
                              cmap=cmap, aspect="auto")
        axis.set(xticks=range(len(families)),
                 xticklabels=[f.removeprefix("A2_").capitalize()
                              if multidimensional else "One-dimensional" for f in families],
                 yticks=range(len(methods)),
                 yticklabels=[DISPLAY_METHODS.get(m, m) for m in methods], title=title)
        fig.colorbar(plotted, ax=axis, fraction=.035)
    fig.suptitle("Per-seed optimum, then mean; labels: score and valid seeds.\n"
                 "Grey: unavailable or not applicable.", fontsize=9)
    fig.savefig(target, bbox_inches="tight", metadata={
        "Title": "Multidimensional accuracy" if multidimensional else "One-dimensional supplement",
        "CreationDate": None, "ModDate": None,
    })
    plt.close(fig)


def build(report_path, paper):
    report_path, paper = Path(report_path).resolve(), Path(paper).resolve()
    report_digest = digest(report_path)
    report = json.loads(report_path.read_text())
    main = accuracy_view(report, True)
    supplement = accuracy_view(report, False)
    cases = main["A"]["cases"]
    if len(cases) != 12 or len(supplement["A"]["cases"]) != 3:
        raise ValueError("Expected the archived 12 multidimensional and 3 one-dimensional cases")
    matched = sum(case["proposed"]["exact_match"]["matched"] for case in cases)
    if matched != 36 or any(case["proposed"]["status"] != "ok" or
                            case["proposed"]["exact_match"]["mismatched"] for case in cases):
        raise ValueError("The selected cases do not support the stated 36 exact matches")

    main_tables, supplement_tables = latex_tables(main), latex_tables(supplement)
    tables = {
        "thesis_main_A": main_tables["A"],
        "thesis_main_A_params": main_tables["A_params"],
    }
    for suffix in ("E", "E_patterns", "E_summary", "E_text"):
        name = suffix.replace("E", "C", 1)
        tables[f"thesis_main_{name}"] = (main_tables[suffix]
            .replace("実験E", "実験C").replace("Experiment E", "Experiment C")
            .replace("tab:thesis_results_e", "tab:thesis_results_c"))
    for suffix in ("A", "A_params"):
        name = "thesis_supplement_1d" + ("_params" if suffix.endswith("params") else "")
        tables[name] = (supplement_tables[suffix]
            .replace("実験A", "補足評価：一次元比較")
            .replace("tab:thesis_results_a", "tab:thesis_supplement_1d"))
    tables["thesis_supplement_ablation"] = (main_tables["C"]
        .replace("実験C", "補足評価：一次元アブレーション")
        .replace("tab:thesis_results_c", "tab:thesis_supplement_ablation"))

    # Explain only the methods that appear in each filtered table.
    tables["thesis_main_A_params"] = (tables["thesis_main_A_params"]
        .replace("LPFIMが（支持率，分割閾値，最小区間長），LPPMが（最大周期，最小継続長，最大累積超過量），RPMが最大周期，", "")
        .replace("RPMの最小出現数と再帰回数，", ""))
    tables["thesis_supplement_1d_params"] = (tables["thesis_supplement_1d_params"]
        .replace("RPMが最大周期，Colocationが参加率閾値，M-Zoomが（密度指標，ブロック数），D-Cubeが（密度指標，ブロック数，質量閾値），CatchCoreが（hs, p, cons, etas），ST-DBSCANが（時間距離，空間距離，最小点数），LISAが近傍規則である。", "RPMが最大周期である。")
        .replace("，LISAの置換回数とシード，Colocationの半径，D-Cubeの選択方針など", "など")
        .replace("圧縮出力の指定は表示から除く。", ""))
    tables["thesis_supplement_1d"] = (tables["thesis_supplement_1d"]
        .replace("全パターン・空間開始点・時間区間成分", "全パターン・時間区間成分")
        .replace("singletonだけの条件を埋込み複数アイテムパターンの復元と解釈しない。", "")
        .replace("既知パターンを入力するLISAとST-DBSCANにはパターンF1を付けない。", "")
        .replace("STCP-Minerは入力ごとに1回の入手可否確認を記録しており，パラメータ探索は行っていない。利用不可を0点とは扱わない。", ""))

    # Keep the archived table/figure outputs byte-identical. These filenames
    # belong only to the current manuscript layout, not the historical stages.
    generated = []
    for name, text in tables.items():
        target = paper / "table" / f"{name}.tex"
        text = text.replace("% Generated by experiments/thesis/report.py from the named fresh run.",
                            "% Generated by experiments/thesis/manuscript.py from the archived report.")
        target.write_text(text)
        generated.append(target)
    for view, name, md in [(main, "thesis_main_A.pdf", True),
                           (supplement, "thesis_supplement_1d.pdf", False)]:
        target = paper / "images" / name
        accuracy_figure(view["A"]["aggregates"], target, md)
        generated.append(target)

    reused = [paper / "table/thesis_results_B.tex",
              paper / "images/thesis_results_B.pdf",
              paper / "images/thesis_results_C.pdf",
              paper / "images/thesis_results_E.pdf"]
    for target in reused:
        expected = report["artifacts"].get(str(target))
        if expected is None or digest(target) != expected:
            raise ValueError(f"Archived artifact differs from its source report: {target}")
    if digest(report_path) != report_digest:
        raise ValueError("Source report changed during rendering")
    relative = lambda p: str(p.relative_to(ROOT))
    mapping = {
        "layout": "multidimensional-thesis-20270101",
        "source_report": relative(report_path), "source_report_sha256": report_digest,
        "renderer": "experiments/thesis/manuscript.py", "renderer_sha256": digest(__file__),
        "main_experiments": {"A": "archived A2 cases", "B": "archived B", "C": "archived E"},
        "supplements": {"one_dimensional_comparison": "archived A1 cases",
                        "one_dimensional_ablation": "archived C"},
        "omitted_from_manuscript": ["archived D"],
        "main_accuracy_cases": [case["id"] for case in cases],
        "main_accuracy_matched_repeats": matched,
        "supplement_accuracy_cases": [case["id"] for case in supplement["A"]["cases"]],
        "source_stage_run_directories": report["stage_run_directories"],
        "generated_artifacts": {relative(p): digest(p) for p in generated},
        "reused_artifacts": {relative(p): digest(p) for p in reused},
        "experiments_rerun": False,
    }
    (paper / "doc/md_manuscript_sources.json").write_text(
        json.dumps(mapping, ensure_ascii=False, indent=2) + "\n")
    return mapping


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--report", type=Path,
                        default=ROOT / "experiments/reports/thesis-20261120-real-32g/report.json")
    parser.add_argument("--paper-dir", type=Path, default=ROOT / "paper/5_修士論文")
    args = parser.parse_args()
    result = build(args.report, args.paper_dir)
    print(json.dumps({"main_accuracy_cases": len(result["main_accuracy_cases"]),
                      "matched_repeats": result["main_accuracy_matched_repeats"],
                      "generated_artifacts": len(result["generated_artifacts"]),
                      "experiments_rerun": False}, ensure_ascii=False))


if __name__ == "__main__":
    main()
