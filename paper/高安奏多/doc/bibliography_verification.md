# 文献同定の確認記録

確認日: 2026-11-19。既存結果の数値は取り込んでいない。

| 対象・BibTeXキー | 確認した情報 | 出典 |
|---|---|---|
| FP-Growth `han2000mining` | Jiawei Han, Jian Pei, Yiwen Yin; ACM SIGMOD Record 29(2), 1–12; 2000 | [Crossref DOI](https://doi.org/10.1145/335191.335372) |
| LPFIM `mahanta2005lpfim` | A. Kakoti Mahanta, F. A. Mazarbhuiya, H. K. Baruah; PReMI 2005; pp. 576–582 | [Crossref DOI](https://doi.org/10.1007/11590316_91)、原論文先頭ページ |
| LPPM `fournierviger2021lppm` | Fournier-Vigerほか5名; Information Sciences 544, 519–548; 2021 | [Crossref DOI](https://doi.org/10.1016/j.ins.2020.09.044) |
| RPM `kiran2015rpm` | R. Uday Kiran, Haichuan Shang, Masashi Toyoda, Masaru Kitsuregawa; “Discovering Recurring Patterns in Time Series”; EDBT 2015 | [著者公開原論文](https://www.tkl.iis.u-tokyo.ac.jp/new/uploads/publication_file/file/693/Paper%2023.pdf)、PAMI `recurringPattern/basic/RPGrowth.py` の参考文献 |
| M-Zoom `shin2018mzoom` | Kijung Shin, Bryan Hooi, Christos Faloutsos; pp. 264–280; 2016 | [Crossref DOI](https://doi.org/10.1007/978-3-319-46128-1_17) |
| Colocation `shekhar2001colocation` | Shashi Shekhar, Yan Huang; SSTD 2001; pp. 236–256 | [Crossref DOI](https://doi.org/10.1007/3-540-47724-1_13) |
| STCP `qian2009stcolocation` | Feng Qian, Liang Yin, Qinming He, Jiangfeng He; ICICISYS 2009; pp. 181–185 | [Crossref DOI](https://doi.org/10.1109/ICICISYS.2009.5358192) |
| D-Cube `shin2017dcube` | Kijung Shin, Bryan Hooi, Jisu Kim, Christos Faloutsos; WSDM 2017; pp. 681–689 | [著者公開原論文](https://www.cs.cmu.edu/~kijungs/papers/dcubeWSDM2017.pdf)、`experiments/third_party/dcube/README.md`; DOI 10.1145/3018661.3018676 は原論文で確認 |
| CatchCore `feng2020catchcore` | Wenjie Feng, Shenghua Liu, Xueqi Cheng; pp. 156–172; ECML PKDD 2019会議、2020年刊行 | [Crossref DOI](https://doi.org/10.1007/978-3-030-46150-8_10)、`experiments/third_party/catchcore/README.md` |
| LISA `anselin1995lisa` | Luc Anselin; Geographical Analysis 27(2), 93–115; 1995 | [Crossref DOI](https://doi.org/10.1111/j.1538-4632.1995.tb00338.x) |
| 空間スキャン統計 `kulldorff1997spatial` | Martin Kulldorff; Communications in Statistics - Theory and Methods 26(6), 1481–1496; 1997 | [Crossref DOI](https://doi.org/10.1080/03610929708831995) |
| ST-DBSCAN `birant2007stdbscan` | Derya Birant, Alp Kut; Data & Knowledge Engineering 60(1), 208–221; 2007 | [Crossref DOI](https://doi.org/10.1016/j.datak.2006.01.013) |
| Sliding-Window Filtering `lee2001sliding` | Chang-Hung Lee, Cheng-Ru Lin, Ming-Syan Chen; CIKM 2001; pp. 263–270 | [Crossref DOI](https://doi.org/10.1145/502585.502630) |
| DSTree `leung2006dstree` | Carson Leung, Quamrul Khan; ICDM 2006; pp. 928–932 | [Crossref DOI](https://doi.org/10.1109/ICDM.2006.62) |
| Apriori-Window `takahashi2026aprioriwindow` | Taihei Takahashi, Kanata Takayasu, Satoshi Suga, Satoshi Kurihara; 2026-04-27公開 | [arXiv:2604.24122](https://arxiv.org/abs/2604.24122) の書誌・著者欄 |

`shin2018mzoom` は既存本文との互換性のためキーを維持しているが，刊行年は2016である。CatchCoreは会議開催年と書籍刊行年を混同せず，BibTeXの `year` を2020とした。

RPMは2015年のRecurring Pattern Growthを対象とし，2017年のpartial periodic-frequent pattern miningを同じ手法として引用しない。Crossrefのタイトル検索で異なる論文が返ったものは採用しなかった。DBLPの取得はbot確認ページとなり，検証根拠には用いていない。

DSAA 2026とAROB 2027の自著情報はリポジトリ内の対応原稿に基づく。AROBは将来刊行のため `To appear` を維持した。この2件の採録・刊行状況を外部データベースで新たに確認したとは主張しない。

原論文の同定と実装の忠実性は別の確認事項である。とくにSTCPは重み付きスライディングウィンドウを定義するため，非重複・無重みの時間分割実装をそのまま原論文準拠と呼ぶことはできない。実験で使用する実装・近似・出力変換は実験プロトコル側に記録する。
