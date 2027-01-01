# リポジトリ全体の整理（2026-12-05）

対象はICCDEだけでなく、3つのアルゴリズムクレート、実験基盤、図・Word生成、文書と生成物。
採掘の定義・公開API・測定結果・論文本文は今回の整理では変更していない。
整理前からの3配置への論文更新とEX-3完了記録は、リファクタリングとは別のコミットで保存する。

## 変更

- MDの4つの重複補助関数を、既に依存する1Dクレートからの再エクスポートへ変更。
  `apriori_window_md::util` の既存APIを保つ。
- SHA-256、JSON保存、標本統計を `experiments/common.py` へ集約。
  既存のJSONの改行規約と旧importを維持し、新規runの凍結対象に共通モジュールを追加。
  図・Word確認ツールも同じストリーム読み込みのハッシュ処理を使う。
- DSAAの3つの描画スクリプトを関数とCLIに分離。旧パスを修正し、読み込み時の書き込みを解消。
  生成先を指定でき、原稿へのコピーは `--publish` で明示する。
- 現行DSAAの表構成と合わない2つの旧自動更新処理を
  [experiments/archive/dsaa-ex2-draft](https://github.com/kanatakayasu/Multi-Dimensional-Apriori-Window/blob/c04f7fd/experiments/archive/dsaa-ex2-draft/README.md)へ移動。
- ICCDEの未掲載図表28ファイルを [archive/assets](../../paper/3_ICCDE2027/archive/assets/README.md)へ移動。
  内容のSHA-256と旧・新パスを保存。旧稿のドライバと再生成先を更新。
- ICCDEの長いREADME・編集指示を現行状態と履歴に分離。旧内容と投稿要件の出典は保持。
  提出用Word出力とLibreOffice確認PDFを [submission/README.md](../../paper/3_ICCDE2027/submission/README.md)で区別。
- 追跡されていたPythonバイトコード2ファイルと、再作成できるローカルキャッシュを削除。
  pytest・Wordロック・TeX中間ファイル・DSAAプレビューをGit対象外に指定。
- ルートに `make test` を追加し、[実験](../../experiments/README.md)・[ツール](../../tools/README.md)の入口を整理。

## 検証

- Rust 108件（1D 20、MD 31、Pair 57）とPython 508件が成功。
  JSONのバイト互換、失敗時の既存ファイル保持、補助関数の境界条件、描画importの副作用を検証した。
- DSAAの3描画処理を一時出力先で実行。ICCDEの日英8枚の測定PNGは整理前とバイト単位で一致。
  6件の出典JSONの集計値も一致。旧表・図も一時出力先で再生成して保存物と一致した。
- ICCDEの日英現行稿と旧詳細稿をコンパイル。現行稿は引き続き各10ページで、未定義参照・欠字・Overfullなし。
- 既存Word・確認PDFの照合ツールが成功。提出ファイル4点は再生成せず、ハッシュ一致を確認。
- 測定記録・原稿・提出ファイル等497ファイルを検証し、489ファイルは同じ場所で不変、8つの表は内容を保って移動。
  これとは別に、移動した全図表28ファイルもハッシュを照合した。

機械可読の結果は [repository-refactor-20261205.json](repository-refactor-20261205.json)。
生ログ・整理前差分・バックアップはローカルの `runs/repository-refactor-20261205/` に保存した。
研究実験は再実行していない。

## 履歴と再現

掲載図の既存出典JSONは、実際に生成した時点のコードハッシュを保持する。
生成時点のツールを先にコミットし、今回の共通化を後続コミットに分けるため、Git履歴から復元できる。
新コードによる一時再生成では、集計値とPNGの完全一致を確認した。
過去のrunの入力・ソース・バイナリ・測定記録や、外部配布コード・テンプレート・ライセンスは保持する。
旧runの再開には既存のソースハッシュ照合が適用され、現在のコードで黙って測定を混在させることはない。
