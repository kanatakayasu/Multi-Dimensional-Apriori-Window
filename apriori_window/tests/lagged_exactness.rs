use std::collections::BTreeSet;
use std::io::Cursor;

use apriori_window::lagged::{find_dense_pairs, io::read_baskets, DensePair, Error, Parameters};

// Independent small-input oracle: count raw basket predicates in every original
// window, without tags, posting-list joins, subset pruning, or the 1D solver.
fn brute_force(baskets: &[Vec<i64>], params: &Parameters) -> Vec<DensePair> {
    let lag = params.lag as usize;
    if lag >= baskets.len() {
        return Vec::new();
    }
    let items: Vec<_> = baskets
        .iter()
        .flatten()
        .copied()
        .collect::<BTreeSet<_>>()
        .into_iter()
        .collect();
    let subsets: Vec<Vec<_>> = (1..(1 << items.len()))
        .map(|bits: usize| {
            items
                .iter()
                .enumerate()
                .filter_map(|(index, &item)| (bits & (1 << index) != 0).then_some(item))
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
            let mut ranges: Vec<(i64, i64)> = Vec::new();
            for start in 0..baskets.len() as i64 {
                let count = (0..baskets.len() - lag)
                    .filter(|&time| {
                        start <= time as i64
                            && time as i64 <= start + params.window_span
                            && left.iter().all(|item| baskets[time].contains(item))
                            && right.iter().all(|item| baskets[time + lag].contains(item))
                    })
                    .count();
                if count >= params.threshold {
                    match ranges.last_mut() {
                        Some((_, end)) if *end == start - 1 => *end = start,
                        _ => ranges.push((start, start)),
                    }
                }
            }
            if !ranges.is_empty() {
                results.push(DensePair {
                    left: left.clone(),
                    right: right.clone(),
                    lag: params.lag,
                    intervals: ranges
                        .iter()
                        .map(|&(a, b)| (a, b + params.window_span))
                        .collect(),
                    dense_start_ranges: ranges,
                });
            }
        }
    }
    results.sort_by(|a, b| a.left.cmp(&b.left).then(a.right.cmp(&b.right)));
    results
}

#[test]
fn grows_itemsets_on_both_sides_without_adding_a_third_time() {
    let baskets = vec![vec![1, 3], vec![2, 4], vec![1, 3], vec![2, 4]];
    let got = find_dense_pairs(&baskets, &Parameters::new(3, 2)).unwrap();
    assert_eq!(got.len(), 9);
    assert!(got.contains(&DensePair {
        left: vec![1, 3],
        right: vec![2, 4],
        lag: 1,
        dense_start_ranges: vec![(0, 0)],
        intervals: vec![(0, 3)],
    }));
}

#[test]
fn requires_only_the_antecedent_inside_the_window() {
    let baskets = vec![vec![1], vec![2]];
    let zero = find_dense_pairs(&baskets, &Parameters::new(0, 1)).unwrap();
    assert_eq!(zero.len(), 1);
    assert_eq!(zero[0].dense_start_ranges, [(0, 0)]);
    assert_eq!(zero[0].intervals, [(0, 0)]);
    assert_eq!(
        find_dense_pairs(&baskets, &Parameters::new(1, 1)).unwrap(),
        vec![DensePair {
            left: vec![1],
            right: vec![2],
            lag: 1,
            dense_start_ranges: vec![(0, 0)],
            intervals: vec![(0, 1)],
        }]
    );
}

#[test]
fn zero_span_cannot_hold_two_distinct_antecedents() {
    assert!(find_dense_pairs(
        &[vec![1], vec![2], vec![1], vec![2]],
        &Parameters::new(0, 2)
    )
    .unwrap()
    .is_empty());
}

#[test]
fn preserves_dense_start_gaps_even_when_coverage_overlaps() {
    let got = find_dense_pairs(
        &[vec![1], vec![2], vec![], vec![], vec![1], vec![2]],
        &Parameters::new(2, 1),
    )
    .unwrap();
    assert_eq!(
        got,
        vec![DensePair {
            left: vec![1],
            right: vec![2],
            lag: 1,
            dense_start_ranges: vec![(0, 0), (2, 4)],
            intervals: vec![(0, 2), (2, 6)],
        }]
    );
}

#[test]
fn unobserved_positions_are_empty_and_coverage_is_not_clipped() {
    let got =
        find_dense_pairs(&[vec![], vec![], vec![1], vec![2]], &Parameters::new(5, 1)).unwrap();
    assert_eq!(got[0].dense_start_ranges, vec![(0, 2)]);
    assert_eq!(got[0].intervals, vec![(0, 7)]);
}

#[test]
fn duplicate_items_do_not_multiply_occurrences() {
    let baskets = vec![vec![1, 1], vec![2, 2]];
    assert!(find_dense_pairs(&baskets, &Parameters::new(2, 2))
        .unwrap()
        .is_empty());
    assert_eq!(
        find_dense_pairs(&baskets, &Parameters::new(1, 1))
            .unwrap()
            .len(),
        1
    );
}

#[test]
fn repeated_items_across_sides_and_direction_are_preserved() {
    let baskets = vec![vec![7], vec![], vec![7]];
    let mut params = Parameters::new(2, 1);
    assert!(find_dense_pairs(&baskets, &params).unwrap().is_empty());
    params.lag = 2;
    assert_eq!(
        find_dense_pairs(&baskets, &params).unwrap(),
        vec![DensePair {
            left: vec![7],
            right: vec![7],
            lag: 2,
            dense_start_ranges: vec![(0, 0)],
            intervals: vec![(0, 2)],
        }]
    );
}

#[test]
fn cannot_infer_joint_occurrence_from_separate_pairs() {
    let got = find_dense_pairs(
        &[vec![1], vec![2], vec![3], vec![2]],
        &Parameters::new(3, 1),
    )
    .unwrap();
    assert!(got.iter().any(|row| row.left == [1] && row.right == [2]));
    assert!(got.iter().any(|row| row.left == [3] && row.right == [2]));
    assert!(!got.iter().any(|row| row.left == [1, 3]));
}

#[test]
fn signed_extreme_item_ids_are_encoded_without_arithmetic() {
    let baskets = vec![vec![i64::MIN], vec![i64::MAX]];
    let params = Parameters::new(1, 1);
    assert_eq!(
        find_dense_pairs(&baskets, &params).unwrap(),
        brute_force(&baskets, &params)
    );
}

#[test]
fn default_search_has_no_pattern_length_cap() {
    let baskets = vec![vec![1, 2, 3], vec![4, 5]];
    let mut params = Parameters::new(1, 1);
    let got = find_dense_pairs(&baskets, &params).unwrap();
    assert_eq!(got.len(), 21);
    assert!(got.iter().any(|row| row.left.len() + row.right.len() == 5));
    params.max_length = Some(2);
    assert_eq!(find_dense_pairs(&baskets, &params).unwrap().len(), 6);
}

#[test]
fn invalid_parameters_return_errors_instead_of_panicking() {
    for (params, expected) in [
        (Parameters::new(-1, 1), Error::InvalidWindowSpan),
        (Parameters::new(1, 0), Error::InvalidThreshold),
        (
            Parameters {
                lag: -2,
                ..Parameters::new(1, 1)
            },
            Error::InvalidLag,
        ),
        (
            Parameters {
                lag: -1,
                ..Parameters::new(1, 1)
            },
            Error::InvalidLag,
        ),
        (
            Parameters {
                max_length: Some(1),
                ..Parameters::new(1, 1)
            },
            Error::InvalidMaxLength,
        ),
    ] {
        assert_eq!(find_dense_pairs(&[], &params), Err(expected));
    }
}

#[test]
fn coordinate_overflow_is_checked_before_calling_the_1d_solver() {
    assert_eq!(
        find_dense_pairs(&[vec![1]], &Parameters::new(i64::MAX, 1)),
        Err(Error::CoordinateOverflow)
    );
}

#[test]
fn empty_streams_and_lags_beyond_the_stream_produce_no_patterns() {
    assert!(find_dense_pairs(&[], &Parameters::new(2, 1))
        .unwrap()
        .is_empty());
    assert!(find_dense_pairs(&[vec![1]], &Parameters::new(2, 1))
        .unwrap()
        .is_empty());
}

#[test]
fn text_reader_preserves_empty_positions() {
    assert_eq!(
        read_baskets(Cursor::new("\n1 1\n\n2\n\n")).unwrap(),
        vec![vec![], vec![1, 1], vec![], vec![2], vec![]]
    );
}

#[test]
fn text_reader_reports_the_invalid_line() {
    let error = read_baskets(Cursor::new("1\n\nnot-an-item\n")).unwrap_err();
    assert!(error.to_string().contains("line 3"));
}

#[test]
fn exhaustive_short_streams_match_direct_original_window_counts() {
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
            for lag in [0, 1, 2, 3] {
                for window_span in [0, 1, 2, 4] {
                    for threshold in [1, 2, 3] {
                        let params = Parameters {
                            lag,
                            ..Parameters::new(window_span, threshold)
                        };
                        assert_eq!(
                            find_dense_pairs(&baskets, &params).unwrap(),
                            brute_force(&baskets, &params),
                            "baskets={baskets:?}, params={params:?}"
                        );
                    }
                }
            }
        }
    }
}
