# TAIMMAからICCDEへの書式移行

実施：2026-11-30。移行元は`paper/TAIMMA2027/`、基準コミットは`f82300a`。
ページ数を一旦考慮せず移行する、というユーザーの指示に従った。
続く確認により、TeXは執筆用の正本とし、最終稿は会議公式Wordテンプレートに移す方針となった。

## 移行内容

| 要素 | ICCDE原稿での扱い |
|---|---|
| 文書クラス | Springer LNCSからACM `acmart` 2.22の`manuscript,screen`へ変更 |
| 投稿時の段組 | 会議配布Wordの1段組と、ACM標準の投稿用サンプルに対応する設定を採用 |
| 本文 | 英日それぞれの全章をコピー。主張・数式・引用キー・ラベル・パラメータ・実測値は維持 |
| アブスト | 本文247語の英文と対応する日本語を維持。ACMに合わせてタイトル生成前に読み込む |
| 著者 | 順序・所属・メールを維持。ACMの個別`author`／`affiliation`へ変換し、日英共通ファイルに集約 |
| キーワード | Data mining／Frequent pattern mining／Temporal pattern mining／Aprioriを維持し、ACMのコンマ区切りへ変換 |
| CCS分類 | `Information systems~Data mining`を追加 |
| 図 | 同じ2図と元データをコピー。ACMの`Description`に視覚情報の代替説明を追加 |
| 定理・証明 | ACMの環境・番号付けへ移行。LNCS用に手動で付けていた証明末尾の記号はACMの自動表示へ統一 |
| 参考文献 | 同じ書誌データ・本文で引用した16件を`ACM-Reference-Format.bst`で整形 |
| 末尾構成 | 謝辞・開示欄→参考文献→付録。番号付きファイル名もこの順へ変更 |
| 未執筆部分 | 実験章・結論・付録、および未確認の謝辞・開示欄は執筆待ち状態を引き継ぐ |

通常Apriori-Windowと有向集合ペア探索を含めた全体を提案手法とする論調を維持した。
EX-3・EX-4のrun ID、凍結済みソース・バイナリ・設定・結果は変更しない。
本文の短縮や証明の移動、図表の削除は行っていない。

## ファイル構成

```text
ICCDE2027/
  eng/main.tex, .latexmkrc, sec/00_abstract.tex ... 09_appendix.tex
  eng/fig/                       説明図・元データ
  jpn/main.tex, .latexmkrc, sec/   日本語版、図は英語版と共用
  frontmatter/                   authors.tex, venue.tex, ccs.tex
  style/                         acmart.cls, ACM-Reference-Format.bst
  research/                      refs.bibと関連研究の調査記録
  doc/                           執筆・実験の記録
  template/                      取得した原本（未改変）
  sources.json                   原本・派生スタイルの出典とハッシュ
```

`style/acmart.cls`は配布元の`acmart.ins`でdocstrip生成し、そのまま保存した。
BibTeXスタイルも原本と同一。`.latexmkrc`がこれらを優先するため、システムに別版のクラスがあっても揃った書式でビルドできる。
原本ZIPおよび展開内容は変更していない。

会議独自のLaTeXオプション・匿名化は公開案内に記載されていないため、現在はACM標準の投稿設定と確認済み著者情報を使う。
日英のタイトル・本文以外の出版メタデータを共通化し、DOI・ISBN・権利許諾は推測して記入していない。
出版版の最終指定は採択後の案内に従う。

## 確認

英語はpdfLaTeX、日本語はXeLaTeXを使い、各ディレクトリで`latexmk main.tex`を実行する。
本文・図表・数式・参考文献・定理と証明の表示、未定義参照、文字のはみ出しを確認する。
移行前後で引用キー・相互参照ラベル・数式・主要本文の一致を照合し、章や図の欠落を防ぐ。
具体的なビルド・照合結果は`migration_checks.json`に保存する。

日英とも現状12ページ。ページ数を理由とした本文編集は、今回の移行の対象にしない。
TAIMMA側は移行前の記録として保持し、以降の修正はICCDE側へ行う。

## 行番号と書式の再確認

初回ビルドではACM汎用の査読サンプルにある`review`を採用したが、ユーザーの指摘を受けて会議配布Wordと再照合した。
Wordには`w:lnNumType`がなく、会議の投稿ページも行番号を指定していないため、日英とも`review`を外した。
現在の設定は`manuscript,screen`で、赤い査読用行番号を表示しない。

| 原稿 | 使用クラス | 段組 |
|---|---|---|
| AROB | 会議専用`AROB` | 2段組 |
| DSAA | `IEEEtran`のconference | 2段組 |
| TAIMMA | Springer `llncs` | 1段組 |
| ICCDE向け草稿 | ACM `acmart`のmanuscript | 1段組 |

会議が指定するWordも1段組で、CCS分類・キーワード・ACM Reference Formatを含む。
ただし会議が直接配布しているのはWordのみであり、LaTeXの受入形式・クラスオプションは明記されていない。
現稿はACM標準クラスを用いた編集用の対応原稿で、Wordの余白や著者欄・柱まで完全に再現したものではない。
Wordの説明にはヘッダー／フッターなしとあるが、取得ファイルにはページ番号のフィールドも含まれる。
ACMの自動書誌表示・柱まで会議指定を再現したとは扱わず、TeXは編集用の近似書式とする。
提出時は公式Wordテンプレートに変換して整えるため、LaTeX版の提出可否を作業の前提にしない。

Word化の最終工程では、数式を編集可能な形式へ変換し、図・表・本文のスタイル、
引用と相互参照、改ページ、ページ数を点検する。自動変換で全要素が保持されるとは仮定しない。
