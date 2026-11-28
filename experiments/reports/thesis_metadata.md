# 修士論文用データセットの再計測

生成: `python3 experiments/thesis/metadata.py`。TSV全行を読み，サンプリング・座標の再基準化は行わない。
非空セル数は元イベント数ではない。同一セル内の重複カテゴリは集合化されているため，支持度はカテゴリを含むセルの数を数える。
軸の実装上の長さは `max + 1`，観測範囲の幅は `max − min + 1` とする。空セルも座標領域に含む。

| データ | 非空セル数 | アイテム数 | 軸長 max+1 | 観測範囲幅 | 平均バスケット長 |
|---|---:|---:|---|---|---:|
| Chicago Crime | 47,217 | 33 | 261 × 20 × 21 | 261 × 20 × 21 | 7.5881 |
| NYPD | 189,481 | 69 | 261 × 43 × 57 | 261 × 43 × 56 | 5.6706 |
| NYC 311 | 135,490 | 232 | 261 × 43 × 57 | 157 × 43 × 56 | 18.1446 |
| USGS | 13,151 | 5 | 1096 × 20 × 20 × 3 | 1096 × 20 × 20 × 3 | 1.1710 |

## Chicago Crime

- 入力: `experiments/data/chicago_crime_3d_bs0p020.tsv`
- SHA-256: `573d1f836dd3ccdf6d5599313605025db1edbebdc22057a0d924f1b9a1616782`
- メタデータSHA-256: `417b3de3b0c65150bcc69fd1ccce0bfb9d87f946a933bc1c501e8b0c7d934dc4`
- 座標重複行: 0，空バスケット行: 0，行内重複アイテム: 0
- アイテム所属総数: 358,288
- 観測時間ビンが覆う範囲: [2018-01-01, 2023-01-02)。元イベント日時の最小・最大とは区別する。

| 軸 | 最小 | 最大 | max+1 | 観測範囲幅 | 観測値種類数 | メタデータ |
|---|---:|---:|---:|---:|---:|---:|
| time | 0 | 260 | 261 | 261 | 261 | 261 |
| latitude | 0 | 19 | 20 | 20 | 20 | 20 |
| longitude | 0 | 20 | 21 | 21 | 21 | 21 |

## NYPD

- 入力: `experiments/data/nyc_crime_3d_bs0p010.tsv`
- SHA-256: `b2fa8ff824777422237e903ffaf824e08893be62a9745ffaf828ec90fc5853c9`
- メタデータSHA-256: `d5a8b99a25bdb2c55da388f7981520601eeae7a0467fbf6fbcf20aa130b24c57`
- 座標重複行: 0，空バスケット行: 0，行内重複アイテム: 0
- アイテム所属総数: 1,074,471
- 観測時間ビンが覆う範囲: [2018-01-01, 2023-01-02)。元イベント日時の最小・最大とは区別する。

| 軸 | 最小 | 最大 | max+1 | 観測範囲幅 | 観測値種類数 | メタデータ |
|---|---:|---:|---:|---:|---:|---:|
| time | 0 | 260 | 261 | 261 | 261 | 261 |
| latitude | 0 | 42 | 43 | 43 | 43 | 43 |
| longitude | 1 | 56 | 57 | 56 | 56 | 58 |

- Axis 2 starts at 1; zero-origin extent 57 differs from observed span 56.
- n_lon_bins=58 differs from TSV zero-origin extent 57. The metadata describes configured bins, including bins with no observed cell.

## NYC 311

- 入力: `experiments/data/nyc_311_3d_bs0p010.tsv`
- SHA-256: `2f8ca3747c67e80434ef378deb041d5306a88f4ef61b98eb60d4a92e92ce514b`
- メタデータSHA-256: `a04c0511686998f3b8911d5cb5431f627d543859b4f98a72a05130c8cd3d6c59`
- 座標重複行: 0，空バスケット行: 0，行内重複アイテム: 0
- アイテム所属総数: 2,458,410
- 観測時間ビンが覆う範囲: [2019-12-30, 2023-01-02)。元イベント日時の最小・最大とは区別する。

| 軸 | 最小 | 最大 | max+1 | 観測範囲幅 | 観測値種類数 | メタデータ |
|---|---:|---:|---:|---:|---:|---:|
| time | 104 | 260 | 261 | 157 | 157 | 157 |
| latitude | 0 | 42 | 43 | 43 | 43 | 43 |
| longitude | 1 | 56 | 57 | 56 | 56 | 58 |

- Axis 0 starts at 104; zero-origin extent 261 differs from observed span 157.
- n_weeks=157 differs from TSV zero-origin extent 261. The metadata counts the observed time span.
- Axis 2 starts at 1; zero-origin extent 57 differs from observed span 56.
- n_lon_bins=58 differs from TSV zero-origin extent 57. The metadata describes configured bins, including bins with no observed cell.
- The source label says 2018-2022, but this TSV contains time bins 104-260 only. Do not describe it as containing observations for all 261 weeks.

## USGS

- 入力: `experiments/data/usgs_eq_4d_california_blat0.5_blon0.5_bdep35.tsv`
- SHA-256: `69ed2300d735302bbe1af15c64a6659d03bc34ee844ee6ca581c8046da54a79d`
- メタデータSHA-256: `111cb55e784de9fa61046d92a54cad3ea87e4d3844dde0a16752d435f7a3d1c1`
- 座標重複行: 0，空バスケット行: 0，行内重複アイテム: 0
- アイテム所属総数: 15,400
- 観測時間ビンが覆う範囲: [2000-01-01, 2021-01-02)。元イベント日時の最小・最大とは区別する。

| 軸 | 最小 | 最大 | max+1 | 観測範囲幅 | 観測値種類数 | メタデータ |
|---|---:|---:|---:|---:|---:|---:|
| time | 0 | 1095 | 1096 | 1096 | 1096 | 1096 |
| latitude | 0 | 19 | 20 | 20 | 20 | 20 |
| longitude | 0 | 19 | 20 | 20 | 20 | 20 |
| depth | 0 | 2 | 3 | 3 | 3 | 20 |

- n_dep_bins=20 differs from TSV zero-origin extent 3. The metadata describes configured bins, including bins with no observed cell.
