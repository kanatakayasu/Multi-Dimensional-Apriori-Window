# WSSIT2027 / SIG-KBS 原稿準備

1次元Apriori-Windowのバッチ処理を対象とする。発表申込締切は**2027年1月18日（月）**。
希望研究会はSIG-KBS。最終的な研究会割当・原稿締切は主催者の案内に従う。

## 申込案

- [フォーム転記用の申込案](submission/application.md): 決定タイトル、著者順、所属、キーワード、研究会希望文。
- [約200字の概要](submission/abstract_ja.txt): 推奨案、196字（句読点・英字を含む、末尾改行を除く）。
- [投稿要件と出典](doc/submission_requirements.md)。

発表者・筆頭著者は高安奏多。著者順は高安奏多、高橋泰平、浜発輝、須賀聖、栗原聡。
須賀聖は関西大学、ほかの4名は慶應義塾大学。現地発表。

## 日本語原稿

- [日本語原稿](jpn/main.tex): 人工知能学会研究会の公式スタイルを用いた本文初稿。
- [PDF](jpn/out/main.pdf)。
- [タイトル・著者・所属](jpn/metadata.tex)。
- [公式配布ファイル](template/README.md): LaTeX、Word、PDF見本を原本のまま保存。

本文は日本語で、英文は公式様式で必要なタイトル・著者・所属・Abstractのみ用意した。
現在はページ数を制約とせず、内容と図の分かりやすさを優先する。圧縮は後の段階で検討する。
序論、関連研究、問題設定、提案手法、実験評価、結論を記述し、
窓の移動と省略範囲を示す図、擬似コード、正しさの説明、アブレーション棒グラフ、スケーラビリティ図、実データの表を含めた。
図1はICCDEの時間軸・窓・横矢印の構成を参考に、日本語の説明とWSSITの例で再描画した。
アブレーション図はICCDEと同様の対数軸の棒グラフとし、WSSITの4構成の平均処理時間を示す。
エラーバーと棒上の数値ラベルは表示しない。
Apriori原論文を引用し、TW-Apriori（SSPMTW）との共通点と、窓・頻度・出力の違いを説明した。
英文Abstractは187語（作成時の機械カウント）で、300語以内。

実験は保存済みrun `arob-20261128-streaming-v1` のバッチ処理15条件・75試行を再集計した。
新規の計時は行っていない。平均・標本標準偏差を各試行と照合し、
同一入力グループの完全な出力リストについて64件の比較を確認した。
当該測定時と現在の採掘処理・入力生成器のソースは一致する。
詳細は [原稿の根拠と確認記録](doc/manuscript_review_20270101.md)、
[機械可読の出典](doc/manuscript_sources.json)、
[再現手順](#再現手順)を参照。

```sh
cd paper/4_WSSIT2027/jpn
latexmk main.tex
```

出力は `jpn/out/main.pdf`。pLaTeX → pBibTeX → dvipdfmxで生成する。
公式スタイルのA4・2段組・ページ番号なしの設定を使用する。
公式原本はShift_JIS、編集用の原稿はUTF-8。

## 論文の範囲

密集アイテムセットとその区間の定義、Scan Stride Skipping、Apriori Interval Pruning、
正しさと計算性能の評価を中心にする。多次元・ストリーミングを含めない。
Laggedは当面含めず、1次元版の主張と評価を整理して不足が残った場合に再検討する。
既発表のApriori-Windowを引用し、今回の説明・評価範囲を明記する。

## 提出前に埋める項目

申込用メールアドレス、連絡用メールアドレス、電話番号、所属学会の区分はフォーム入力時に記入する。
本文の連絡先脚注も原稿提出前に追加する。申込フォームへの送信はまだ行っていない。

## 再現手順

本文: [paper/4_WSSIT2027/jpn/main.tex](jpn/main.tex)。

### 保存済みの測定

本稿は `arob-20261128-streaming-v1` のバッチ条件のみを再集計する。
原記録は [report.json](../../experiments/reports/arob-20261128-streaming-v1/report.json)、
[trials.jsonl](../../experiments/reports/arob-20261128-streaming-v1/trials.jsonl)、
[environment.json](../../experiments/reports/arob-20261128-streaming-v1/environment.json) にある。
生ログは `runs/arob-20261128-streaming-v1/raw/` に保存されている。
保存済みの出典JSONにある `paper/ICCDE2027/` は改名前のパスで、現在は `paper/3_ICCDE2027/` に対応する。

### 図表と出典の再生成

リポジトリのルートから実行する。

```sh
MPLCONFIGDIR=/private/tmp/wssit-mplconfig python3 tools/scripts/gen_figs.py \
  --wssit-report experiments/reports/arob-20261128-streaming-v1/report.json
```

この処理は、新規の採掘や計時を行わない。
図中の日本語にはTeX Live付属の `HaranoAjiGothic-Regular.otf` を使用する。
`kpsewhich` とmatplotlibが必要。
15条件75試行の保存済み生ログを読み、ハッシュ、完全な出力、平均・標本標準偏差を照合する。
測定時と現在のコア処理・生成器・入力が一致することも確認する。

出力:

- `paper/4_WSSIT2027/jpn/fig/stride_skipping.pdf` と `.png`: 密集・非密集窓からの移動と省略する開始点。
  ICCDEの通常版ストライド図の構成を参考に、WSSITの例と記号を用いて日本語で再描画。
  窓内出現数は直接計数して確認。参考元のファイル・ハッシュを出典JSONに記録。
- `paper/4_WSSIT2027/jpn/fig/scalability.pdf`: 保存済み計時の平均と標本標準偏差。
- `paper/4_WSSIT2027/jpn/fig/ablation.pdf` と `.png`: 4構成の平均処理時間。エラーバー・数値ラベルは表示しない。
  ICCDEの棒グラフの配色と対数軸を参考に、WSSITの保存済みバッチ測定（元記録のEX-3）から描画。
- `paper/4_WSSIT2027/jpn/table/casas.tex` と、数値確認用の補助出力 `ablation.tex`。
- `paper/4_WSSIT2027/doc/manuscript_sources.json`: 条件と生ログの参照・検証結果。

### PDF

```sh
cd paper/4_WSSIT2027/jpn
latexmk main.tex
```

`out/main.pdf` が生成される。公式の `jsaisig.sty` を使用する。
本文は日本語で、英語Abstractは第一種研究会の300語以内の指定に従う。

### 数値の意味

実験環境はApple M2 Max、64 GiB、Rust 1.88.0、release、Rayon 1 thread。
各条件5独立プロセス。計時範囲はバッチ採掘関数で、
入力生成・読込、fingerprint、結果整列・JSON直列化を含まない。
Peak RSSはこれらを含むworker全体である。
速度比は平均時間の比、誤差は固定入力に対する計時の標本標準偏差。

EX-3の4構成は普通のApriori候補生成・部分集合検査を共有する。
Naiveは窓走査の省略と区間による枝刈りを無効化した比較構成。
合成系列では集合長の制限なし、CASASは4以下。
出力区間は密集開始点の成分 `[a,b]` に対する `[a,b+W]` であり、
区間が重なる別成分も別々に保持する。
