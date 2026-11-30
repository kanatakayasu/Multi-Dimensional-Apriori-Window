# EX-1・EX-2の確定プロトコル

日付：2026-11-30。初期案は[experiment_design.md](experiment_design.md)。
本書はICCDEで追加実行するEX-1・EX-2の条件を確定する。
凍結済みのEX-3・EX-4の測定は変更しない。

## EX-1

- 実行ID：`iccde-20261130-ex1-v1`。
- 設定：`experiments/configs/iccde2027_ex1.json`。
- 2アイテム・長さ0〜4の341系列×Wの6値×θの4値×Gの6値＝49,104条件。
- 乱数系列200本（seed 20261130，3〜4アイテム，長さ8〜30）と14境界事例を加える。
- Rustの有向5構成・通常前処理変更3構成・比較2構成と，Pythonの有向5構成・比較2構成を全条件で照合。
  単一ラグではRust/Pythonのタグ還元も照合する。全構成でサイズ上限なし。
- 正解は既存の独立列挙`python/reference.py`。窓と全後件を直接調べる。
- G=[0,0]ではペアAPIのX∪Yによる集約を通常版・独立通常列挙と照合する。
- 入力，正解出力，全実装の出力ハッシュを`cases.jsonl.gz`に保存。不一致なら当該出力も保存して停止する。
- 結果：49,318条件，ペア比較871,276件，ラグ0比較163,900件で不一致0。
  この比較件数を独立な入力数とは呼ばない。

## EX-2の比較実装

- **Full**：通常版の前処理を含む提案法。
- **Window-Apriori**：窓ごとに有向Aprioriを実行。ソート済み同時位置列キャッシュは窓間共有，
  支持度は二ポインタで計数しθに達すれば検査を終了。窓間で頻出ペアの探索状態は共有しない。
- **Global-Match + Localize**：G∩[0,W]で全体の有効前件数がθ以上のペアを拡張し，
  保持した最初の後件を使って端点走査で局所化。局所非密集の親も全体頻出なら拡張する。
- **Fixed-tag**（補助）：固定ラグgで左右のタグ付き系列に変換し，W−gで通常AWを実行して
  元のWによる被覆を復元。変換・採掘・復元をすべて含む。範囲ラグには使わない。

前二つの比較名は本実験の構成名であって，既存論文の原実装名ではない。
POERMH原実装の取得・仕様照合は[別記](../research/poermh_audit.md)。
初回EX-2の条件凍結時点では外部候補生成器の完全性・Java/Rust統合計測が未検証だったため、
このrunには追加しなかった。その後、[別プロトコル](poermh_protocol.md)で完全性検証と
比較を完了した。[結果](poermh_results.md)を参照。既存runは変更していない。

## 予備測定と本測定の規模の選定

予備測定`iccde-20261130-ex2-pilot-v1`はseed 202700を使い，4配置×T=1,000/10,000×3構成，
localizedのT=100,000×3構成，固定ラグ1/6/12×2構成の33試行を実施した。
全試行が上限内に終了し，12群で完全出力が一致した。予備測定は本集計から除外する。

反復を含む本測定に先立ち，**予備測定で全比較法が30秒以内だった最大の共通Tを4配置の
共通規模とし，localizedについては同じ基準を満たす大きいTも残す**規則で条件を固定する。
これは予備測定後の実行費用に基づく選定であり，初期案のTをそのまま実施したとは扱わない。
Fullの速度比や有利不利は選定基準にしない。

- denseのWindow-AprioriはT=1,000で21.63秒，T=10,000で300.57秒。
- localizedのWindow-AprioriはT=10,000で8.79秒，T=100,000で115.40秒。
- したがって共通T=1,000と，localized追加T=10,000を本測定に採用する。
- T=10,000の他配置やT=100,000は予備測定値として保持し，本測定の平均・標準偏差に混ぜない。
  EX-2の主結論は採用した規模に限定する。大規模な提案内部の評価は既存EX-4に示す。

## 本測定

- 実行ID：`iccde-20261130-ex2-v1`。
- 設定：`experiments/configs/iccde2027_ex2.json`。
- N=24，W=120，θ=10，G=[1,12]。
- 主要比較：4配置×T=1,000×3構成＋localizedのT=10,000×3構成＝15条件。
- 固定ラグ補助：localized，T=10,000，g=1/6/12，FullとFixed-tag＝6条件。
- 21条件×5 seed（202701〜202705）×3反復＝**315試行**。
- 上限は予備測定と同じ600秒・8 GiB，パターンサイズ上限なし。
- 各試行は新しいRust release worker，Rayon 1スレッド，固定seedで無作為順に直列実行。
- 解析・正規化・スレッドプール初期化・シリアライズは主計時外。前処理・位置列・探索・出力保持を含む。
- 反復平均をseedごとに求め，5 seed間の平均と標本標準偏差を報告する。
- 実時計とmonotonic時計の経過差が5秒を超えた測定は速度を見ずに除外し，元記録を保存して再実行。
- 性能測定中にコンパイルやテストを走らせない。原稿のテキスト編集は並行して進める。
- 各入力・設定の完全な出力をgzip保存し，構成・反復間でバイト列を照合する。
  件数だけでは一致としない。timeout/memory limitを隠さず完了率に含める。

## 再実行

```sh
CARGO_TARGET_DIR=runs/iccde-build/timing cargo build --manifest-path apriori_window_pair/Cargo.toml --release --bin iccde_worker --locked
python3 -m experiments.iccde.correctness --run-id iccde-NEW-ex1
python3 -m experiments.iccde.benchmark --config experiments/configs/iccde2027_ex2.json --run-id iccde-NEW-ex2
python3 -m experiments.iccde.report iccde-NEW-ex2
```

既存runを上書きしない。再開時は同一ソース・設定・バイナリ・入力を照合して`--resume`を使う。
論文用表とEX-4図の反映は`python3 -m experiments.iccde.paper_assets`で再生成する。

本測定完了後の追記：315/315試行が成功し，40群で完全出力が一致した。
時計不連続による除外・追加再測定は0件。[結果と解釈](ex12_results.md)を参照。
