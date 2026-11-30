# POERMH原実装の仕様照合（2026-11-30）

SPMF公式配布のJavaソースを取得した。取得URL・SHA-256と主要ファイルのハッシュは
[poermh_source.json](poermh_source.json)に記録した。原ソースと配布ZIPは
`runs/iccde-poermh-source-20261130/`に保持する。原実装は改変していない。
以下は初回の静的監査記録である。その後，候補生成器への適応と49,318条件の完全性検証を
完了した。現行の設定と比較計測は[適応プロトコル](../doc/poermh_protocol.md)を優先する。

対象は`ca/pfv/spmf/algorithms/episodes/poerm/AlgoPOERMHeadFrequency.java`と
`algorithmmanager/descriptions/DescriptionAlgoPOERMH.java`。
公式説明は <https://www.philippe-fournier-viger.com/spmf/Head_POERM_episode_rules.php>。

## 確認できた事項

| 論点 | 原実装 | 本課題への含意 |
|---|---|---|
| パラメータ | Minimum Support, XSpan, YSpan, Minimum confidence, Winlen, Without timestamps（DescriptionAlgoPOERMH.java:102以降） | 任意の最小ラグを独立に指定する引数はない |
| 左右の同時性 | XSpan内に前件を拡張（本体384–440行），YSpan内に後件を拡張（557–585行） | XSpan=YSpan=1で同時集合に限定できる可能性がある。0を設定するのではない |
| 前後関係 | `i = 1 + anitValue.end; i < span + anitValue.start`（501行） | 同時刻の左右を直接列挙しない。正のラグは上端が排他的なので対応時に+1が必要 |
| 計数 | `antiStart`が増えたときに`realRuleCount`を増やす（529–535行） | 異なる前件開始位置を数える点が近い |
| 閾値 | 前件出現数がminSupport以上（491–494行），規則は前件数×minConfidenceで選別（539行ほか） | 我々の局所前件数θとは異なる。通常の信頼度をそのまま使うと局所密集ペアを落とし得る |
| 後件の前処理 | 単項出現数minSupport×minConfidence以上を保持（326–349行） | 希少な後件が多くの前件を支える例を落とさない設定が必要 |
| 空時刻 | 時刻自動付与モードでは空行を読み飛ばしてから時刻を増やす（213–253行） | 入力の空時刻が圧縮される。明示時刻形式`items|timestamp`を用いる必要がある |
| 出力 | 全体の規則と支持度・信頼度 | 密集窓開始位置と被覆成分を求める局所化は別途必要 |

## 初回EX-2時点での扱い（後続の適応実験とは区別）

原実装を実行して得たネイティブ規則を、そのまま本課題と同一の出力として比較することはできない。
ただし、これは「POERMHは適応できない」という結論ではない。
正のラグに限定し、XSpan=YSpan=1、適切なWinlen、選別を十分緩めたconfidenceで
候補を作り、我々の局所化で絞る構成は検討できる。最小ラグは後処理でも制限できる。

この候補生成構成の完全性は、左右の共有、自己遷移、空時刻、境界、G=[0,0]も含む
EX-1と同じ出力検証をまだ通していない。Javaの候補生成とRustの局所化を合わせた
計時・メモリ計測も今回の実装には含めていない。このため、今回のEX-2の数値比較は
RustのWindow-Apriori、Global-Match + Localize、Full、および固定ラグ還元に限定する。
前二者をPOERMHの実装や外部既存法の測定値とは呼ばない。

CP-growthは周期的再出現区間を出す別課題のため、既存設計どおり出力の意味の比較対象として扱い、
今回の同一出力比較には混ぜない。
