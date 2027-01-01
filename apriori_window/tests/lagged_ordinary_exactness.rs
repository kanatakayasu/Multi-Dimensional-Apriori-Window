use std::collections::{BTreeMap, BTreeSet};

use apriori_window::lagged::{
    find_dense_cooccurrences, find_dense_pairs_in_range, DenseItemset, Error, RangeParameters,
};

// Independent ordinary-window oracle, without Apriori, postings or interval pruning.
fn brute_force(
    baskets: &[Vec<i64>],
    width: i64,
    threshold: usize,
    limit: Option<usize>,
) -> Vec<DenseItemset> {
    let items: Vec<_> = baskets
        .iter()
        .flatten()
        .copied()
        .collect::<BTreeSet<_>>()
        .into_iter()
        .collect();
    let mut results = Vec::new();
    for bits in 1_usize..(1 << items.len()) {
        let subset: Vec<_> = items
            .iter()
            .enumerate()
            .filter_map(|(i, &item)| (bits & (1 << i) != 0).then_some(item))
            .collect();
        if limit.is_some_and(|n| subset.len() > n) {
            continue;
        }
        let mut starts: Vec<(i64, i64)> = Vec::new();
        for s in 0..baskets.len() as i64 {
            let count = baskets
                .iter()
                .enumerate()
                .filter(|(t, row)| {
                    s <= *t as i64
                        && *t as i64 <= s + width
                        && subset.iter().all(|item| row.contains(item))
                })
                .count();
            if count >= threshold {
                match starts.last_mut() {
                    Some((_, end)) if *end == s - 1 => *end = s,
                    _ => starts.push((s, s)),
                }
            }
        }
        if !starts.is_empty() {
            results.push(DenseItemset {
                items: subset,
                intervals: starts.iter().map(|&(a, b)| (a, b + width)).collect(),
                dense_start_ranges: starts,
            });
        }
    }
    results.sort_by(|a, b| a.items.cmp(&b.items));
    results
}

#[test]
fn ordinary_prepass_matches_raw_windows_and_zero_lag_pair_unions() {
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
            for width in [0, 1, 2, 4] {
                for threshold in [1, 2, 3] {
                    let ordinary =
                        find_dense_cooccurrences(&baskets, width, threshold, None).unwrap();
                    assert_eq!(ordinary, brute_force(&baskets, width, threshold, None));
                    let pairs = find_dense_pairs_in_range(
                        &baskets,
                        &RangeParameters::new(width, threshold, 0, 0),
                    )
                    .unwrap();
                    let mut unions = BTreeMap::new();
                    for pair in pairs {
                        let items: Vec<_> = pair
                            .left
                            .into_iter()
                            .chain(pair.right)
                            .collect::<BTreeSet<_>>()
                            .into_iter()
                            .collect();
                        let record = DenseItemset {
                            items: items.clone(),
                            dense_start_ranges: pair.dense_start_ranges,
                            intervals: pair.intervals,
                        };
                        if let Some(existing) = unions.insert(items, record.clone()) {
                            assert_eq!(existing, record);
                        }
                    }
                    assert_eq!(ordinary, unions.into_values().collect::<Vec<_>>());
                }
            }
        }
    }
}

#[test]
fn zero_width_duplicates_and_singleton_limit_are_supported() {
    let baskets = vec![vec![2, 1, 1], vec![], vec![1, 2, 3]];
    for limit in [None, Some(1), Some(2)] {
        let got = find_dense_cooccurrences(&baskets, 0, 1, limit).unwrap();
        assert_eq!(got, brute_force(&baskets, 0, 1, limit));
        assert_eq!(got[0].dense_start_ranges, [(0, 0), (2, 2)]);
    }
    assert!(find_dense_cooccurrences(&baskets, 0, 2, None)
        .unwrap()
        .is_empty());
}

#[test]
fn ordinary_validation_and_extreme_coordinates_are_safe() {
    assert_eq!(
        find_dense_cooccurrences(&[], -1, 1, None),
        Err(Error::InvalidWindowSpan)
    );
    assert_eq!(
        find_dense_cooccurrences(&[], 1, 0, None),
        Err(Error::InvalidThreshold)
    );
    assert_eq!(
        find_dense_cooccurrences(&[], 1, 1, Some(0)),
        Err(Error::InvalidItemsetMaxLength)
    );
    assert_eq!(
        find_dense_cooccurrences(&[vec![1]], i64::MAX, 1, None),
        Err(Error::CoordinateOverflow)
    );
    let baskets = vec![vec![i64::MIN, i64::MIN, i64::MAX]];
    assert_eq!(
        find_dense_cooccurrences(&baskets, i64::MAX - 1, 1, None).unwrap(),
        brute_force(&baskets, i64::MAX - 1, 1, None)
    );
}
