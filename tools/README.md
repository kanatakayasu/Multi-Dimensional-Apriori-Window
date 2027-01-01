# 原稿用ツール

すべてのコマンドはリポジトリルートから実行する。
英語・Wordの原稿更新は、それぞれユーザーの明示指示がある場合に行う。

| スクリプト | 用途 |
|---|---|
| `scripts/gen_figs.py` | ICCDEの説明図・監査済み測定図、AROBの測定図・ラベル修正の入口 |
| `scripts/iccde_ex1_figs.py` | EX-1の掲載ラグ・配置を選択し、F1/Jaccardヒートマップを描く |
| `scripts/iccde_ex23_figs.py` | 設定に従ってEX-2とEX-3の片方または両方を描く |
| `scripts/iccde_ex4_figs.py` | 現在は未掲載の実データ事例図を再生成する |
| `scripts/iccde_profile_labels.py` | 日英の配置名を共通管理する |
| `scripts/wssit_figs.py` | 保存済みの測定結果からWSSITの図・表を再生成する |
| `scripts/artifact_utils.py` | 直接実行されるツールから実験共通のハッシュ処理を使う |
| `scripts/build_iccde_word.py` | 英語TeXを公式Wordテンプレートへ変換する |
| `scripts/check_iccde_submission.py` | 日英TeX・生成Word・確認PDFを照合する |

## 図

```sh
python3 tools/scripts/gen_figs.py --help
python3 tools/scripts/gen_figs.py --iccde-ordinary-jpn --output-dir runs/figure-preview
```

現在の3配置の測定図を生成するコマンドは
[掲載範囲と再現手順](../paper/3_ICCDE2027/doc/three_profiles_20261205.md)にまとめている。
`--output-dir` で一時出力先を指定できる。EX-2のみ・EX-3のみの選択では他方の図を変更せず、
出典をそれぞれ `ex2_measurement_source.json`、`ex3_measurement_source.json` に保存する。

モード未指定の旧説明図と、`--iccde-stride`・`--iccde-antecedent`・`--iccde-ex4-report` の既定出力先は
`paper/3_ICCDE2027/archive/assets/` 配下。現行図フォルダに旧図を混在させない。

## Word

依存関係、変換コマンド、LibreOfficeの確認手順は
[word_build.md](../paper/3_ICCDE2027/doc/word_build.md)を参照する。
Microsoft WordとLibreOfficeでは改ページが異なるため、生成稿の確認PDFと、ユーザーがWordから出力した提出用PDFを区別する。
[提出ファイル一覧](../paper/3_ICCDE2027/submission/README.md)。
