# 再開後の最終検証（2026-11-20）

対象は `runs/thesis-20261119-fresh`。A〜Eの実行は2026-11-20 02:36（日本時間）に終了しており，再開後に採掘やパラメータ探索を重複実行していない。保存された出力から集計・図表を生成し，修士論文へ反映した。

## 実行状態

- 記録は1,818件。成功1,803件，STCP-Minerの利用不可12件，都市データの時間切れ3件。
- A：提案手法は15条件・45計時反復すべてで独立GTの全区間列と一致。実行可能な比較手法の1,551設定はすべて成功。STCP-Minerの12件はパラメータ探索数ではなく入力別の利用可否確認数。
- B：15条件，各3反復が成功。次元比較の設計変更は保留。
- C：4構成，各3計時反復と別ビルドの計数が成功。全出力一致。
- D：バッチ3条件とストリーミング12条件，各3反復が成功。36ストリーミング反復の全区間列がバッチと一致。
- E：USGSは3反復が成功。Chicago Crime，NYPD，NYC 311はwarmupが180秒の時間上限に達し，後続の計時反復は規定どおり中止。完全な出力は未取得。

## 実装検証

リポジトリルートで実施した。

```sh
python3 -m pytest apriori_window_md/python/tests experiments/thesis/tests -q
cargo test --manifest-path apriori_window_1d/Cargo.toml --locked --all-features
cargo test --manifest-path apriori_window_md/Cargo.toml --locked --all-features
```

Pythonは244件成功。Rustは1Dが14件，MDが29件（doc test 1件を含む）成功した。Pythonではesdaの将来の検定既定値変更に関する警告2件が出た。今回の実験の版と検定規約は固定している。

## 集計・原稿の検証

```sh
python3 -m experiments.thesis.report --run-dir runs/thesis-20261119-fresh
cd paper/高安奏多
latexmk -interaction=nonstopmode -halt-on-error main.tex
```

- 結果表7ファイル，結果図5ファイルを生成。各表ファイルは複数の表を含み得る。
- 図表の配置・注記を修正した前後で，設定，A〜Eの集計値，状態件数，入力ハッシュが変わっていないことを比較確認した。
- `report.json` の全 `source_sha256` と `artifacts` を実ファイルに照合した。
- [原稿PDF](../../../paper/5_修士論文/out/main.pdf) は84ページ。未解決の引用・相互参照，overfull boxはない。
- 和英要旨，結果図A〜E，結果表，採用パラメータ表をPDFから描画して確認した。結果図は対応する実験の節内へ配置した。
- 文書クラスに対するcaptionの既定設定警告と，研究業績の欧文行にunderfull box 1件が残る。ビルドエラーではなく，文字欠落やはみ出しはない。
- `git -c core.whitespace=cr-at-eol diff --check` は成功。既存のCRLFファイルを一括変換していない。

## 解釈と残る制約

STCP-Minerの未評価と都市データ3件の時間切れは未解消である。閾値・最大パターン長・入力を変更して成功結果に置き換えていない。

実験Aの移動条件は正解が単一アイテムだけであり，複数アイテムの移動領域の回復性能を示さない。実験Dの三次元・更新間隔1でも67.6%の成分がEOFで確定するため，通常出力の遅延とEOF割合を併記した。`Δ=T`は同一のバッチ採掘関数を1回呼び，観測された時間短縮をアルゴリズムの優位とは解釈しない。

題目，計算量の説明，実験Bの次元比較設計に関する既存の合意は維持した。
