use std::collections::BTreeSet;

use apriori_window::lagged::{
    find_dense_pairs, find_dense_pairs_in_range, DenseRangePair, Error, Parameters, RangeParameters,
};

// Direct existential counting over raw baskets and original windows. This does
// not use earliest completions, position-list joins, endpoint sweeps or pruning.
fn brute_force(baskets: &[Vec<i64>], params: &RangeParameters) -> Vec<DenseRangePair> {
    let items: Vec<_> = baskets
        .iter()
        .flatten()
        .copied()
        .collect::<BTreeSet<_>>()
        .into_iter()
        .collect();
    let subsets: Vec<Vec<_>> = (1..(1_usize << items.len()))
        .map(|bits| {
            items
                .iter()
                .enumerate()
                .filter_map(|(i, &item)| (bits & (1 << i) != 0).then_some(item))
                .collect()
        })
        .collect();
    let mut results = Vec::new();
    for left in &subsets {
        for right in &subsets {
            if params
                .max_length
                .is_some_and(|limit| left.len() + right.len() > limit)
            {
                continue;
            }
            let mut starts: Vec<(i64, i64)> = Vec::new();
            for start in 0..baskets.len() as i64 {
                let count = baskets
                    .iter()
                    .enumerate()
                    .filter(|&(time, basket)| {
                        start <= time as i64
                            && time as i64 <= start + params.window_span
                            && left.iter().all(|item| basket.contains(item))
                            && baskets.iter().enumerate().any(|(end, later)| {
                                let lag = end as i64 - time as i64;
                                params.min_lag <= lag
                                    && lag <= params.max_lag
                                    && right.iter().all(|item| later.contains(item))
                            })
                    })
                    .count();
                if count >= params.threshold {
                    match starts.last_mut() {
                        Some((_, end)) if *end == start - 1 => *end = start,
                        _ => starts.push((start, start)),
                    }
                }
            }
            if !starts.is_empty() {
                results.push(DenseRangePair {
                    left: left.clone(),
                    right: right.clone(),
                    min_lag: params.min_lag,
                    max_lag: params.max_lag,
                    intervals: starts
                        .iter()
                        .map(|&(a, b)| (a, b + params.window_span))
                        .collect(),
                    dense_start_ranges: starts,
                });
            }
        }
    }
    results.sort_by(|a, b| a.left.cmp(&b.left).then(a.right.cmp(&b.right)));
    results
}

fn pair<'a>(rows: &'a [DenseRangePair], left: &[i64], right: &[i64]) -> &'a DenseRangePair {
    rows.iter()
        .find(|row| row.left == left && row.right == right)
        .unwrap()
}

#[test]
fn lags_longer_than_window_count_shared_future_consequent_once_per_antecedent() {
    let baskets = [vec![1, 1], vec![1], vec![], vec![], vec![2], vec![2]];
    for (width, threshold, expected) in [(0, 1, vec![(0, 1)]), (1, 2, vec![(0, 0)])] {
        let params = RangeParameters::new(width, threshold, 3, 5);
        let got = find_dense_pairs_in_range(&baskets, &params).unwrap();
        assert_eq!(got, brute_force(&baskets, &params));
        assert_eq!(pair(&got, &[1], &[2]).dense_start_ranges, expected);
    }
}

#[test]
fn comparison_apis_match_direct_counts_when_consequents_are_outside_windows() {
    use apriori_window::lagged::comparators::{localize_candidates, mine, Method};
    let baskets = [vec![1, 3], vec![1, 3], vec![], vec![2], vec![2, 4]];
    for width in [0, 1, 2, 5] {
        for (lo, hi) in [(0, 0), (1, 1), (3, 3), (2, 4), (0, 4)] {
            for threshold in [1, 2, 3] {
                let params = RangeParameters::new(width, threshold, lo, hi);
                let expected = brute_force(&baskets, &params);
                for method in [
                    Method::WindowApriori,
                    Method::GlobalLocalize,
                    Method::FixedTag,
                ] {
                    if !matches!(method, Method::FixedTag) || lo == hi {
                        assert_eq!(mine(&baskets, &params, method).unwrap(), expected);
                    }
                }
                let candidates = expected.iter().map(|r| (r.left.clone(), r.right.clone()));
                assert_eq!(
                    localize_candidates(&baskets, &params, candidates).unwrap(),
                    expected
                );
            }
        }
    }
}

#[test]
fn combines_distinct_lags_without_multiplying_one_start() {
    let baskets = vec![vec![1], vec![], vec![2], vec![1], vec![], vec![], vec![2]];
    let got = find_dense_pairs_in_range(&baskets, &RangeParameters::new(6, 2, 1, 3)).unwrap();
    assert_eq!(got.len(), 1);
    assert_eq!(pair(&got, &[1], &[2]).dense_start_ranges, [(0, 0)]);
    assert!(find_dense_pairs_in_range(
        &[vec![1], vec![2], vec![2]],
        &RangeParameters::new(2, 2, 1, 2)
    )
    .unwrap()
    .is_empty());
}

#[test]
fn one_rare_consequent_can_support_multiple_distinct_starts() {
    let got = find_dense_pairs_in_range(
        &[vec![1], vec![1], vec![1], vec![2]],
        &RangeParameters::new(3, 3, 1, 3),
    )
    .unwrap();
    assert_eq!(
        got,
        vec![DenseRangePair {
            left: vec![1],
            right: vec![2],
            min_lag: 1,
            max_lag: 3,
            dense_start_ranges: vec![(0, 0)],
            intervals: vec![(0, 3)],
        }]
    );
}

#[test]
fn antecedent_gives_window_boundaries_even_when_consequent_is_outside() {
    let mut baskets = vec![vec![]; 9];
    baskets[4] = vec![1];
    baskets[6] = vec![2];
    baskets[8] = vec![2];
    let got = find_dense_pairs_in_range(&baskets, &RangeParameters::new(5, 1, 1, 5)).unwrap();
    assert_eq!(pair(&got, &[1], &[2]).dense_start_ranges, [(0, 4)]);
    assert_eq!(pair(&got, &[1], &[2]).intervals, [(0, 9)]);
}

#[test]
fn lower_and_upper_lag_bounds_are_inclusive() {
    let baskets = vec![vec![1], vec![2], vec![], vec![2]];
    for (lo, hi) in [(1, 1), (2, 3), (3, 3)] {
        let got = find_dense_pairs_in_range(&baskets, &RangeParameters::new(3, 1, lo, hi)).unwrap();
        assert_eq!(pair(&got, &[1], &[2]).dense_start_ranges, [(0, 0)]);
    }
    let got = find_dense_pairs_in_range(&baskets, &RangeParameters::new(3, 1, 2, 2)).unwrap();
    assert!(!got.iter().any(|r| r.left == [1] && r.right == [2]));
}

#[test]
fn maximum_lag_beyond_window_or_i64_addition_limit_is_safe() {
    let baskets = vec![vec![i64::MIN], vec![i64::MAX]];
    for width in [1, i64::MAX - 2] {
        let params = RangeParameters::new(width, 1, 1, i64::MAX);
        let got = find_dense_pairs_in_range(&baskets, &params).unwrap();
        assert_eq!(got, brute_force(&baskets, &params));
        assert_eq!(got.len(), 1);
    }
}

#[test]
fn split_consequent_times_do_not_create_a_simultaneous_itemset() {
    let baskets = vec![vec![1], vec![2], vec![3]];
    let got = find_dense_pairs_in_range(&baskets, &RangeParameters::new(2, 1, 1, 2)).unwrap();
    assert_eq!(pair(&got, &[1], &[2]).dense_start_ranges, [(0, 0)]);
    assert_eq!(pair(&got, &[1], &[3]).dense_start_ranges, [(0, 0)]);
    assert!(!got.iter().any(|r| r.right == [2, 3]));
}

#[test]
fn later_joint_consequent_is_not_lost_by_parent_earliest_end_compression() {
    let baskets = vec![vec![1], vec![2], vec![3], vec![2, 3]];
    let got = find_dense_pairs_in_range(&baskets, &RangeParameters::new(3, 1, 1, 3)).unwrap();
    assert_eq!(pair(&got, &[1], &[2, 3]).dense_start_ranges, [(0, 0)]);
}

#[test]
fn split_antecedent_times_do_not_create_a_simultaneous_itemset() {
    let baskets = vec![vec![1], vec![3], vec![2]];
    let got = find_dense_pairs_in_range(&baskets, &RangeParameters::new(2, 1, 1, 2)).unwrap();
    assert!(!got.iter().any(|r| r.left == [1, 3]));
}

#[test]
fn self_transitions_duplicates_and_overlapping_occurrences_are_supported() {
    let params = RangeParameters::new(3, 2, 1, 3);
    let baskets = vec![vec![7, 7], vec![], vec![7], vec![7]];
    let got = find_dense_pairs_in_range(&baskets, &params).unwrap();
    assert_eq!(got, brute_force(&baskets, &params));
    assert_eq!(pair(&got, &[7], &[7]).dense_start_ranges, [(0, 0)]);
}

#[test]
fn retains_dense_start_gaps_when_coverage_intervals_overlap() {
    let got = find_dense_pairs_in_range(
        &[vec![1], vec![2], vec![], vec![], vec![1], vec![2]],
        &RangeParameters::new(2, 1, 1, 2),
    )
    .unwrap();
    let row = pair(&got, &[1], &[2]);
    assert_eq!(row.dense_start_ranges, [(0, 0), (2, 4)]);
    assert_eq!(row.intervals, [(0, 2), (2, 6)]);
}

#[test]
fn pattern_sizes_have_no_implicit_cap_and_can_be_limited_explicitly() {
    let baskets = vec![vec![1, 2, 3], vec![4, 5]];
    let mut params = RangeParameters::new(1, 1, 1, 5);
    let got = find_dense_pairs_in_range(&baskets, &params).unwrap();
    assert_eq!(got.len(), 21);
    assert_eq!(pair(&got, &[1, 2, 3], &[4, 5]).dense_start_ranges, [(0, 0)]);
    params.max_length = Some(2);
    assert_eq!(
        find_dense_pairs_in_range(&baskets, &params).unwrap().len(),
        6
    );
}

#[test]
fn rejects_invalid_parameters_and_coordinate_overflow() {
    for (params, expected) in [
        (RangeParameters::new(-1, 1, 1, 2), Error::InvalidWindowSpan),
        (RangeParameters::new(2, 0, 1, 2), Error::InvalidThreshold),
        (RangeParameters::new(2, 1, -2, 2), Error::InvalidLag),
        (RangeParameters::new(2, 1, -1, 2), Error::InvalidLag),
        (RangeParameters::new(2, 1, 3, 2), Error::InvalidLagRange),
        (
            RangeParameters {
                max_length: Some(1),
                ..RangeParameters::new(2, 1, 1, 2)
            },
            Error::InvalidMaxLength,
        ),
    ] {
        assert_eq!(find_dense_pairs_in_range(&[], &params), Err(expected));
    }
    assert_eq!(
        find_dense_pairs_in_range(&[vec![1]], &RangeParameters::new(i64::MAX, 1, 1, 2)),
        Err(Error::CoordinateOverflow)
    );
}

#[test]
fn empty_input_and_impossible_windows_have_no_patterns() {
    for baskets in [vec![], vec![vec![1, 2]], vec![vec![1], vec![2]]] {
        for params in [
            RangeParameters::new(0, 2, 1, 3),
            RangeParameters::new(5, 1, 3, 6),
            RangeParameters::new(1, 2, 1, 3),
        ] {
            assert!(find_dense_pairs_in_range(&baskets, &params)
                .unwrap()
                .is_empty());
        }
    }
}

#[test]
fn exhaustive_short_streams_match_oracle_and_degenerate_ranges_match_fixed_lags() {
    let alphabet = [vec![], vec![1], vec![2], vec![1, 2]];
    for length in 0..=3 {
        for mut code in 0..4_usize.pow(length as u32) {
            let baskets: Vec<_> = (0..length)
                .map(|_| {
                    let row = alphabet[code % 4].clone();
                    code /= 4;
                    row
                })
                .collect();
            for (lo, hi) in [
                (0, 0),
                (0, 2),
                (1, 1),
                (1, 2),
                (1, 3),
                (2, 2),
                (2, 3),
                (3, 5),
            ] {
                for width in [0, 1, 2, 4] {
                    for threshold in [1, 2, 3] {
                        let params = RangeParameters::new(width, threshold, lo, hi);
                        let got = find_dense_pairs_in_range(&baskets, &params).unwrap();
                        assert_eq!(
                            got,
                            brute_force(&baskets, &params),
                            "{baskets:?}, {params:?}"
                        );
                        if lo == hi {
                            let fixed = find_dense_pairs(
                                &baskets,
                                &Parameters {
                                    lag: lo,
                                    ..Parameters::new(width, threshold)
                                },
                            )
                            .unwrap();
                            assert_eq!(got.len(), fixed.len());
                            for (range, fixed) in got.iter().zip(fixed) {
                                assert_eq!(range.left, fixed.left);
                                assert_eq!(range.right, fixed.right);
                                assert_eq!(range.dense_start_ranges, fixed.dense_start_ranges);
                                assert_eq!(range.intervals, fixed.intervals);
                            }
                        }
                    }
                }
            }
        }
    }
}

#[test]
fn seeded_larger_itemsets_match_direct_window_oracle() {
    let mut seed = 2026112801_u64;
    let mut next = || {
        seed = seed.wrapping_mul(6364136223846793005).wrapping_add(1);
        seed >> 32
    };
    for _ in 0..140 {
        let length = next() % 14;
        let baskets: Vec<_> = (0..length)
            .map(|_| {
                [-7, 2, 5, 13]
                    .into_iter()
                    .filter(|_| next() % 2 == 0)
                    .collect()
            })
            .collect();
        let min_lag = (next() % 4 + 1) as i64;
        let params = RangeParameters {
            window_span: (next() % 12) as i64,
            threshold: (next() % 4 + 1) as usize,
            min_lag,
            max_lag: min_lag + (next() % 4) as i64,
            max_length: [None, Some(2), Some(3), Some(4), Some(5)][next() as usize % 5],
        };
        assert_eq!(
            find_dense_pairs_in_range(&baskets, &params).unwrap(),
            brute_force(&baskets, &params),
            "{baskets:?}, {params:?}"
        );
    }
}

#[test]
fn full_left_dense_intervals_prune_windows_where_only_the_directed_parents_are_dense() {
    let baskets = vec![
        vec![1, 2],
        vec![1],
        vec![2],
        vec![3],
        vec![],
        vec![],
        vec![1, 2],
        vec![1, 2],
        vec![3],
    ];
    let params = RangeParameters::new(4, 2, 1, 4);
    let got = find_dense_pairs_in_range(&baskets, &params).unwrap();
    assert_eq!(pair(&got, &[1], &[3]).dense_start_ranges, [(0, 0), (3, 6)]);
    assert_eq!(pair(&got, &[2], &[3]).dense_start_ranges, [(0, 0), (2, 6)]);
    assert_eq!(pair(&got, &[1, 2], &[3]).dense_start_ranges, [(3, 6)]);
    assert_eq!(got, brute_force(&baskets, &params));
}

#[test]
fn globally_frequent_but_locally_sparse_antecedents_produce_no_pairs() {
    let baskets = vec![vec![1], vec![2], vec![], vec![], vec![], vec![1], vec![2]];
    assert!(
        find_dense_pairs_in_range(&baskets, &RangeParameters::new(2, 2, 1, 2))
            .unwrap()
            .is_empty()
    );
}

#[test]
fn zero_and_positive_lags_share_the_same_distinct_start_count() {
    let baskets = vec![vec![1, 2], vec![2], vec![1], vec![2]];
    let params = RangeParameters::new(3, 2, 0, 2);
    let got = find_dense_pairs_in_range(&baskets, &params).unwrap();
    assert_eq!(got, brute_force(&baskets, &params));
    assert_eq!(pair(&got, &[1], &[2]).dense_start_ranges, [(0, 0)]);
}

#[test]
fn every_experimental_variant_matches_raw_window_oracle() {
    use apriori_window::lagged::experiment::{
        mine_with_options, MiningOptions, OrdinaryVariant, Variant,
    };
    let alphabet = [vec![], vec![1], vec![2], vec![1, 2]];
    for length in 0..=3 {
        for code in 0..4_usize.pow(length) {
            let baskets: Vec<_> = (0..length)
                .map(|i| alphabet[(code / 4_usize.pow(i)) % 4].clone())
                .collect();
            for width in [0, 1, 3] {
                for threshold in [1, 2] {
                    for (min_lag, max_lag) in [(0, 0), (0, 2), (1, 3)] {
                        let params = RangeParameters::new(width, threshold, min_lag, max_lag);
                        let expected = brute_force(&baskets, &params);
                        for variant in [
                            Variant::Full,
                            Variant::LeftOnly,
                            Variant::ParentOnly,
                            Variant::NoInterval,
                            Variant::StartScan,
                            Variant::NoIntervalNoSkip,
                        ] {
                            let run = mine_with_options(
                                &baskets,
                                &params,
                                MiningOptions {
                                    variant,
                                    ordinary_variant: OrdinaryVariant::Full,
                                },
                            )
                            .unwrap();
                            assert_eq!(
                                run.patterns, expected,
                                "{variant:?} {params:?} {baskets:?}"
                            );
                            if matches!(
                                variant,
                                Variant::ParentOnly
                                    | Variant::NoInterval
                                    | Variant::NoIntervalNoSkip
                            ) {
                                assert_eq!(run.prepass_seconds, 0.0);
                                if let Some(metrics) = run.metrics {
                                    assert!(metrics.ordinary_output.is_empty());
                                }
                            }
                        }
                    }
                }
            }
        }
    }
}

#[test]
fn ordinary_prepass_ablations_preserve_complete_directed_output() {
    use apriori_window::lagged::experiment::{
        mine_with_options, MiningOptions, OrdinaryVariant, Variant,
    };
    let mut seed = 20261129_u64;
    for _ in 0..75 {
        let mut baskets = Vec::new();
        for _ in 0..12 {
            let mut basket = Vec::new();
            for item in [0, 3, 7] {
                seed = seed.wrapping_mul(6364136223846793005).wrapping_add(1);
                if seed >> 62 == 0 {
                    basket.push(item);
                }
            }
            baskets.push(basket);
        }
        for width in [0, 5] {
            let params = RangeParameters::new(width, 1, 0, 4);
            let expected = brute_force(&baskets, &params);
            for ordinary_variant in [
                OrdinaryVariant::Full,
                OrdinaryVariant::Naive,
                OrdinaryVariant::StrideOnly,
                OrdinaryVariant::PruningOnly,
            ] {
                let run = mine_with_options(
                    &baskets,
                    &params,
                    MiningOptions {
                        variant: Variant::Full,
                        ordinary_variant,
                    },
                )
                .unwrap();
                assert_eq!(run.patterns, expected);
                #[cfg(feature = "experiment-metrics")]
                assert_eq!(
                    run.metrics.unwrap().ordinary_output,
                    apriori_window::lagged::find_dense_cooccurrences(&baskets, width, 1, None)
                        .unwrap()
                );
            }
        }
    }
}

#[cfg(feature = "experiment-metrics")]
#[test]
fn no_interval_no_skip_evaluates_all_candidate_starts_without_prepass() {
    use apriori_window::lagged::experiment::{
        mine_with_options, MiningOptions, OrdinaryVariant, Variant,
    };
    let data = vec![
        vec![0],
        vec![0],
        vec![],
        vec![],
        vec![1],
        vec![],
        vec![0],
        vec![],
        vec![1],
    ];
    let params = RangeParameters::new(1, 2, 3, 4);
    let run = mine_with_options(
        &data,
        &params,
        MiningOptions {
            variant: Variant::NoIntervalNoSkip,
            ordinary_variant: OrdinaryVariant::Full,
        },
    )
    .unwrap();
    assert_eq!(run.patterns, brute_force(&data, &params));
    assert_eq!(run.prepass_seconds, 0.0);
    let metrics = run.metrics.unwrap();
    assert!(metrics.ordinary_output.is_empty());
    assert!(metrics.counters.candidate_starts > 0);
    assert_eq!(
        metrics.counters.start_evaluations,
        metrics.counters.candidate_starts
    );
    assert_eq!(metrics.counters.stride_evaluations, 0);
    assert_eq!(metrics.counters.stride_skipped_starts, 0);
}
