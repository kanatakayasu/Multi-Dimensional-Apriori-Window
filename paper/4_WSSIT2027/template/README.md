# 人工知能学会研究会 公式テンプレート

取得日: 2027-01-01

- [配布ページ](https://www.ai-gakkai.or.jp/sig/announce/sig-style/)
- [公式ZIP](https://www.ai-gakkai.or.jp/download/jsai_sig-1_0_0.zip)
- [第一種研究会の原稿執筆案内](https://www.ai-gakkai.or.jp/pdf/sig/sig_manuscript.pdf)

`jsai_sig-1_0_0/` はZIPの内容をバイト単位でそのまま保存したもの。
出典、ZIPと各ファイルのSHA-256は [source.json](source.json) に記録した。

| ファイル | 用途 |
|---|---|
| `jsaisig.sty` | 日本語原稿で使用する公式LaTeXスタイル |
| `templatev1.tex` | LaTeXひな形（Shift_JIS） |
| `samplev1.tex` | LaTeX記入例（Shift_JIS） |
| `samplev1.pdf` | 公式PDF見本 |
| `templatev1.dot` | Wordテンプレート |
| `fig.eps` | 見本用の図 |
| `readme.txt` | 公式説明（Shift_JIS） |

編集は原本に加えず、`../jpn/` のUTF-8原稿に行う。
`../jpn/.latexmkrc` がこのディレクトリの `jsaisig.sty` を読み込む。
学会誌・論文誌のスタイルではなく、研究会投稿用のスタイルである。
