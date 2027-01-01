use std::collections::BTreeMap;

use apriori_window::multidim::md_apriori::{find_dense_itemsets_nd, MdNDParams};
use apriori_window::multidim::streaming::{ConfirmedInterval, MdStreamMiner};

type Raw = Vec<(Vec<f64>, Vec<i64>)>;
type Key = (Vec<i64>, Vec<usize>);
type Intervals = BTreeMap<Key, Vec<(usize, usize)>>;

fn normalize(rows: &[ConfirmedInterval]) -> Intervals {
    let mut result: Intervals = BTreeMap::new();
    for row in rows {
        result
            .entry((row.pattern.clone(), row.spatial_start.clone()))
            .or_default()
            .push((row.start, row.end));
    }
    for intervals in result.values_mut() {
        intervals.sort_unstable();
    }
    result
}

fn stream(raw: &Raw, params: &MdNDParams, delta: usize) -> Vec<ConfirmedInterval> {
    let mut miner = MdStreamMiner::new(params.clone()).unwrap();
    let mut tick = delta - 1;
    let mut output = Vec::new();
    for (coords, items) in raw {
        let time = miner.time_bin(coords).unwrap();
        while tick < time {
            output.extend(miner.advance_watermark(tick).unwrap());
            tick += delta;
        }
        miner.push(coords, items).unwrap();
    }
    output.extend(miner.finish());
    assert!(miner.finish().is_empty());
    assert_eq!(miner.buffered_transactions(), 0);
    output
}

// Independent exhaustive enumeration: no spatial distribution or interval
// solver shared with either implementation. Fixtures use integer coordinates.
fn brute(raw: &Raw, params: &MdNDParams) -> Intervals {
    let d = params.window_bins.len();
    let last = raw.last().map_or(0, |(c, _)| c[0] as usize);
    let mut origins = vec![Vec::new()];
    for axis in 1..d {
        let max = raw.iter().map(|(c, _)| c[axis] as usize).max().unwrap_or(0);
        origins = origins
            .into_iter()
            .flat_map(|origin| {
                (0..=max).map(move |s| {
                    let mut next = origin.clone();
                    next.push(s);
                    next
                })
            })
            .collect();
    }
    let mut output: Intervals = BTreeMap::new();
    for mask in 1..8 {
        let pattern: Vec<i64> = (1..=3).filter(|i| mask & (1 << (i - 1)) != 0).collect();
        if params.max_length.is_some_and(|k| pattern.len() > k) {
            continue;
        }
        for origin in &origins {
            let mut starts = Vec::new();
            for left in 0..=last {
                let count = raw
                    .iter()
                    .filter(|(c, items)| {
                        pattern.iter().all(|i| items.contains(i))
                            && (left..left + params.window_bins[0]).contains(&(c[0] as usize))
                            && origin.iter().enumerate().all(|(j, s)| {
                                (*s..*s + params.window_bins[j + 1]).contains(&(c[j + 1] as usize))
                            })
                    })
                    .count();
                if count >= params.threshold {
                    starts.push(left);
                }
            }
            let span = params.window_bins[0] - 1;
            for left in starts {
                let intervals = output.entry((pattern.clone(), origin.clone())).or_default();
                if let Some((_, end)) = intervals.last_mut() {
                    if *end - span + 1 == left {
                        *end = left + span;
                        continue;
                    }
                }
                intervals.push((left, left + span));
            }
        }
    }
    output
}

#[test]
fn streams_match_batch_and_exhaustive_oracle_in_one_to_four_dimensions() {
    for d in 1..=4 {
        for seed in 0..8 {
            let raw: Raw = (0..12)
                .flat_map(|t| {
                    (0..2).map(move |row| {
                        let mut coords = vec![t as f64];
                        coords.extend((1..d).map(|axis| ((t + row + axis + seed) % 3) as f64));
                        let items = (1..=3)
                            .filter(|i| (t * 7 + row * 3 + *i + seed) % 5 < 3)
                            .map(|i| i as i64)
                            .collect();
                        (coords, items)
                    })
                })
                .collect();
            let params = MdNDParams {
                bin_sizes: vec![1.0; d],
                window_bins: vec![3; d],
                threshold: 3,
                max_length: None,
                ..Default::default()
            };
            let expected = brute(&raw, &params);
            let batch: Intervals = find_dense_itemsets_nd(&raw, &params)
                .into_iter()
                .flat_map(|(p, regions)| {
                    regions
                        .into_iter()
                        .map(move |r| ((p.clone(), r.spatial_start), r.intervals))
                })
                .collect();
            assert_eq!(batch, expected, "batch d={d} seed={seed}");
            for (use_t_stride, use_apriori_prune) in [(false, false), (true, false), (false, true)]
            {
                let variant = MdNDParams {
                    use_t_stride,
                    use_apriori_prune,
                    ..params.clone()
                };
                let actual: Intervals = find_dense_itemsets_nd(&raw, &variant)
                    .into_iter()
                    .flat_map(|(p, regions)| {
                        regions
                            .into_iter()
                            .map(move |r| ((p.clone(), r.spatial_start), r.intervals))
                    })
                    .collect();
                assert_eq!(
                    actual, expected,
                    "variant stride={use_t_stride} prune={use_apriori_prune} d={d} seed={seed}"
                );
            }
            for delta in [1, 2, 5, 100] {
                let actual = stream(&raw, &params, delta);
                assert_eq!(
                    normalize(&actual),
                    expected,
                    "stream d={d} seed={seed} delta={delta}"
                );
                assert!(actual
                    .iter()
                    .filter(|r| !r.end_of_stream)
                    .all(|r| r.emitted_at > r.end));
            }
        }
    }
}

#[test]
fn long_component_is_not_split_and_history_is_evicted() {
    let params = MdNDParams {
        bin_sizes: vec![1.0, 1.0],
        window_bins: vec![3, 1],
        threshold: 2,
        ..Default::default()
    };
    let mut miner = MdStreamMiner::new(params).unwrap();
    for t in 0..100 {
        miner.push(&[t as f64, 0.0], &[1]).unwrap();
        assert!(miner.advance_watermark(t).unwrap().is_empty());
        assert!(miner.buffered_transactions() <= 2);
    }
    let output = miner.advance_watermark(102).unwrap();
    assert_eq!(
        normalize(&output),
        BTreeMap::from([((vec![1], vec![0]), vec![(0, 100)])])
    );
    assert!(miner.advance_watermark(200).unwrap().is_empty());
    assert_eq!(
        (miner.buffered_transactions(), miner.open_components()),
        (0, 0)
    );
}

#[test]
fn duplicate_times_are_transactions_not_cross_transaction_cooccurrences() {
    let params = MdNDParams {
        bin_sizes: vec![1.0, 1.0],
        window_bins: vec![2, 1],
        threshold: 2,
        ..Default::default()
    };
    let raw = vec![
        (vec![1.0, 0.0], vec![1, 1]),
        (vec![1.0, 0.0], vec![1]),
        (vec![1.0, 0.0], vec![2]),
        (vec![1.0, 0.0], vec![2]),
    ];
    assert_eq!(
        normalize(&stream(&raw, &params, 1)),
        BTreeMap::from([
            ((vec![1], vec![0]), vec![(0, 2)]),
            ((vec![2], vec![0]), vec![(0, 2)])
        ])
    );
}

#[test]
fn separate_components_survive_overlapping_coverage_intervals() {
    let params = MdNDParams {
        bin_sizes: vec![1.0],
        window_bins: vec![3],
        threshold: 2,
        ..Default::default()
    };
    let raw = vec![
        (vec![0.0], vec![1]),
        (vec![0.0], vec![1]),
        (vec![4.0], vec![1]),
        (vec![4.0], vec![1]),
    ];
    assert_eq!(
        normalize(&stream(&raw, &params, 1)),
        BTreeMap::from([((vec![1], vec![]), vec![(0, 2), (2, 6)])])
    );
}

#[test]
fn raw_coordinates_use_the_same_bins_as_batch() {
    let params = MdNDParams {
        bin_sizes: vec![0.5, 2.0],
        window_bins: vec![2, 2],
        threshold: 2,
        ..Default::default()
    };
    let raw = vec![
        (vec![0.5, 2.1], vec![1]),
        (vec![0.9, 3.9], vec![1]),
        (vec![2.0, 4.0], vec![1]),
    ];
    let expected: Intervals = find_dense_itemsets_nd(&raw, &params)
        .into_iter()
        .flat_map(|(p, rs)| {
            rs.into_iter()
                .map(move |r| ((p.clone(), r.spatial_start), r.intervals))
        })
        .collect();
    assert_eq!(normalize(&stream(&raw, &params, 1)), expected);
}

#[test]
fn invalid_input_and_watermarks_leave_valid_state_usable() {
    let params = MdNDParams {
        bin_sizes: vec![1.0],
        window_bins: vec![2],
        threshold: 1,
        ..Default::default()
    };
    for windows in [vec![], vec![0], vec![1], vec![2, 2]] {
        assert!(MdStreamMiner::new(MdNDParams {
            window_bins: windows,
            ..params.clone()
        })
        .is_err());
    }
    let mut miner = MdStreamMiner::new(params).unwrap();
    for coords in [vec![], vec![f64::NAN], vec![f64::INFINITY], vec![-1.0]] {
        assert!(miner.push(&coords, &[1]).is_err());
    }
    miner.push(&[2.0], &[1]).unwrap();
    assert!(miner.push(&[1.0], &[1]).is_err());
    assert!(miner.advance_watermark(1).is_err());
    assert!(miner.advance_watermark(2).unwrap().is_empty());
    assert!(miner.push(&[2.0], &[1]).is_err());
    assert!(miner.advance_watermark(1).is_err());
    assert_eq!(miner.finish().len(), 1);
    assert!(miner.finish().is_empty());
    assert!(miner.push(&[3.0], &[1]).is_err());
}

#[test]
fn empty_stream_and_sparse_idle_watermarks_are_supported() {
    let mut miner = MdStreamMiner::new(MdNDParams::default()).unwrap();
    assert!(miner.advance_watermark(100).unwrap().is_empty());
    assert!(miner.finish().is_empty());
}

#[test]
fn closed_window_matches_one_dimensional_api_and_uncapped_stream() {
    let transactions = vec![vec![1, 2, 3, 4]; 6];
    let params = MdNDParams {
        window_bins: apriori_window::multidim::window::bins_from_spans(&[2]).unwrap(),
        threshold: 2,
        ..Default::default()
    };
    let raw: Raw = transactions
        .iter()
        .enumerate()
        .map(|(t, b)| (vec![t as f64], b.clone()))
        .collect();
    let expected: Intervals =
        apriori_window::oned::find_dense_itemsets(&transactions, 2, 2, usize::MAX)
            .into_iter()
            .map(|(p, intervals)| {
                (
                    (p, vec![]),
                    intervals
                        .into_iter()
                        .map(|(a, e)| (a as usize, e as usize))
                        .collect(),
                )
            })
            .collect();
    assert_eq!(expected.len(), 15);
    assert!(expected.contains_key(&(vec![1, 2, 3, 4], vec![])));
    assert_eq!(normalize(&stream(&raw, &params, 2)), expected);
}
