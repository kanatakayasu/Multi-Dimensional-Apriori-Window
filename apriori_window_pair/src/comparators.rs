//! Same-task experimental comparators, not implementations of external papers.
//!
//! All methods share the input contract and simultaneous-posting cache with the
//! proposed miner. Candidate growth and support domains differ as documented.

use std::collections::{BTreeMap, BTreeSet};

use serde::{Deserialize, Serialize};

use crate::experiment::Metrics;
use crate::range::Postings;
use crate::{find_dense_cooccurrences, DenseRangePair, Error, RangeParameters};

type Pattern = (Vec<i64>, Vec<i64>);
type Ranges = Vec<(i64, i64)>;

/// Comparison implementation used for ICCDE EX-2.
#[derive(Debug, Clone, Copy, Serialize, Deserialize)]
#[serde(rename_all = "kebab-case")]
pub enum Method {
    /// Independent Apriori search in each original observation window.
    WindowApriori,
    /// Global antecedent support followed by endpoint-sweep localization.
    GlobalLocalize,
    /// Side-tagged ordinary Apriori-Window reduction for one fixed lag.
    FixedTag,
}

fn parents((left, right): &Pattern) -> Vec<Pattern> {
    let mut result = Vec::new();
    for (side, items) in [left, right].into_iter().enumerate() {
        if items.len() > 1 {
            for i in 0..items.len() {
                let mut reduced = items.clone();
                reduced.remove(i);
                result.push(if side == 0 {
                    (reduced, right.clone())
                } else {
                    (left.clone(), reduced)
                });
            }
        }
    }
    result
}

fn search(
    left_items: &[i64],
    right_items: &[i64],
    limit: usize,
    mut frequent: impl FnMut(&Pattern) -> bool,
) {
    let mut candidates: BTreeSet<_> = left_items
        .iter()
        .flat_map(|&a| right_items.iter().map(move |&b| (vec![a], vec![b])))
        .collect();
    for size in 2..=limit {
        if candidates.is_empty() {
            break;
        }
        let level: BTreeSet<_> = candidates.into_iter().filter(&mut frequent).collect();
        candidates = BTreeSet::new();
        if size == limit {
            break;
        }
        for (left, right) in &level {
            for &item in left_items {
                if left.last().is_some_and(|&last| item > last) {
                    let mut extended = left.clone();
                    extended.push(item);
                    candidates.insert((extended, right.clone()));
                }
            }
            for &item in right_items {
                if right.last().is_some_and(|&last| item > last) {
                    let mut extended = right.clone();
                    extended.push(item);
                    candidates.insert((left.clone(), extended));
                }
            }
        }
        candidates.retain(|key| parents(key).iter().all(|parent| level.contains(parent)));
    }
}

fn witnesses<'a>(
    left: &'a [i64],
    right: &'a [i64],
    params: &'a RangeParameters,
) -> impl Iterator<Item = (i64, i64)> + 'a {
    let mut j = 0;
    left.iter().filter_map(move |&t| {
        while j < right.len() && right[j] - t < params.min_lag {
            j += 1;
        }
        right
            .get(j)
            .copied()
            .filter(|&e| e - t <= params.max_lag.min(params.window_span))
            .map(|e| (t, e))
    })
}

fn append(ranges: &mut Ranges, lo: i64, hi: i64) {
    if let Some((_, last)) = ranges.last_mut() {
        if *last + 1 == lo {
            *last = hi;
            return;
        }
    }
    ranges.push((lo, hi));
}

fn localize(matches: &[(i64, i64)], params: &RangeParameters) -> Ranges {
    let mut events: BTreeMap<i64, (usize, usize)> = BTreeMap::new();
    for &(t, e) in matches {
        events.entry((e - params.window_span).max(0)).or_default().0 += 1;
        events.entry(t + 1).or_default().1 += 1;
    }
    let mut ranges = Vec::new();
    let mut previous = None;
    let mut count = 0;
    for (point, (entering, leaving)) in events {
        if let Some(lo) = previous {
            if count >= params.threshold {
                append(&mut ranges, lo, point - 1);
            }
        }
        count -= leaving;
        count += entering;
        previous = Some(point);
    }
    ranges
}

fn record((left, right): Pattern, ranges: Ranges, params: &RangeParameters) -> DenseRangePair {
    DenseRangePair {
        left,
        right,
        min_lag: params.min_lag,
        max_lag: params.max_lag,
        intervals: ranges
            .iter()
            .map(|&(a, b)| (a, b + params.window_span))
            .collect(),
        dense_start_ranges: ranges,
    }
}

fn within(times: &[i64], start: i64, end: i64) -> &[i64] {
    &times[times.partition_point(|&t| t < start)..times.partition_point(|&t| t <= end)]
}

/// Localize an externally generated candidate superset without growing it.
///
/// Candidate normalization, deduplication, simultaneous postings, temporal
/// matching, and output construction are performed here. Completeness is the
/// caller's responsibility: this function never repairs missing candidates.
///
/// # Errors
/// Returns [`Error`] for invalid parameters, coordinate overflow, or empty sides.
pub fn localize_candidates(
    baskets: &[Vec<i64>],
    params: &RangeParameters,
    candidates: impl IntoIterator<Item = (Vec<i64>, Vec<i64>)>,
) -> Result<Vec<DenseRangePair>, Error> {
    params.validate(baskets.len())?;
    let mut unique = BTreeSet::new();
    for (mut left, mut right) in candidates {
        if left.is_empty() || right.is_empty() {
            return Err(Error::EmptyCandidateSide);
        }
        left.sort_unstable();
        left.dedup();
        right.sort_unstable();
        right.dedup();
        if params
            .max_length
            .is_none_or(|n| left.len() + right.len() <= n)
        {
            unique.insert((left, right));
        }
    }
    let mut postings = Postings::new(baskets);
    let mut metrics = Metrics::default();
    let mut output = Vec::new();
    for pair in unique {
        let left = postings.for_items(&pair.0, &mut metrics);
        let right = postings.for_items(&pair.1, &mut metrics);
        let matches: Vec<_> = witnesses(&left, &right, params).collect();
        let ranges = localize(&matches, params);
        if !ranges.is_empty() {
            output.push(record(pair, ranges, params));
        }
    }
    Ok(output)
}

fn tagged(baskets: &[Vec<i64>], params: &RangeParameters) -> Result<Vec<DenseRangePair>, Error> {
    let items: Vec<_> = baskets
        .iter()
        .flatten()
        .copied()
        .collect::<BTreeSet<_>>()
        .into_iter()
        .collect();
    let n = i64::try_from(items.len()).map_err(|_| Error::CoordinateOverflow)?;
    n.checked_mul(2).ok_or(Error::CoordinateOverflow)?;
    let ids: BTreeMap<_, _> = items
        .iter()
        .enumerate()
        .map(|(i, &item)| (item, i as i64))
        .collect();
    let lag = params.min_lag as usize;
    let transformed: Vec<Vec<i64>> = (0..baskets.len() - lag)
        .map(|t| {
            baskets[t]
                .iter()
                .map(|i| ids[i])
                .chain(baskets[t + lag].iter().map(|i| n + ids[i]))
                .collect()
        })
        .collect();
    let mut results = Vec::new();
    for row in find_dense_cooccurrences(
        &transformed,
        params.window_span - params.min_lag,
        params.threshold,
        params.max_length,
    )? {
        let (left, right): (Vec<_>, Vec<_>) = row.items.into_iter().partition(|&i| i < n);
        if !left.is_empty() && !right.is_empty() {
            results.push(record(
                (
                    left.into_iter().map(|i| items[i as usize]).collect(),
                    right.into_iter().map(|i| items[(i - n) as usize]).collect(),
                ),
                row.dense_start_ranges,
                params,
            ));
        }
    }
    results.sort_unstable_by(|a, b| (&a.left, &a.right).cmp(&(&b.left, &b.right)));
    Ok(results)
}

/// Mine exactly the same directed-pair outputs using a comparison method.
///
/// Global search grows all globally frequent parents even if their local dense
/// starts are empty. Window search shares cached simultaneous postings, but no
/// frequent-pair lattice or support results across windows. Its two-pointer
/// support check stops once the threshold is reached. Fixed tagging includes
/// transformation, ordinary mining and reconstruction in this call.
///
/// # Errors
/// Returns [`Error`] for invalid parameters, coordinate overflow, or a range
/// lag passed to the fixed-lag reduction.
pub fn mine(
    baskets: &[Vec<i64>],
    params: &RangeParameters,
    method: Method,
) -> Result<Vec<DenseRangePair>, Error> {
    let length = params.validate(baskets.len())?;
    if matches!(method, Method::FixedTag) && params.min_lag != params.max_lag {
        return Err(Error::InvalidLagRange);
    }
    if params.min_lag >= length || params.window_span < params.min_lag {
        return Ok(Vec::new());
    }
    let anchors = length - params.min_lag;
    if params.threshold as u128
        > (anchors as u128).min((params.window_span - params.min_lag) as u128 + 1)
    {
        return Ok(Vec::new());
    }
    if matches!(method, Method::FixedTag) {
        return tagged(baskets, params);
    }
    let mut postings = Postings::new(baskets);
    let mut metrics = Metrics::default();
    let limit = params
        .max_length
        .unwrap_or(usize::MAX)
        .min(2 * postings.singletons.len());
    let mut results = BTreeMap::new();
    if matches!(method, Method::GlobalLocalize) {
        let left_items: Vec<_> = postings
            .singletons
            .iter()
            .filter_map(|(&i, ts)| (ts.len() >= params.threshold).then_some(i))
            .collect();
        let right_items: Vec<_> = postings.singletons.keys().copied().collect();
        search(&left_items, &right_items, limit, |pattern| {
            let left = postings.for_items(&pattern.0, &mut metrics);
            let right = postings.for_items(&pattern.1, &mut metrics);
            let matches: Vec<_> = witnesses(&left, &right, params).collect();
            if matches.len() < params.threshold {
                return false;
            }
            let ranges = localize(&matches, params);
            if !ranges.is_empty() {
                results.insert(pattern.clone(), ranges);
            }
            // Global support, not localized output, controls lattice growth.
            true
        });
    } else {
        for s in 0..anchors {
            let end = s + params.window_span;
            let left_items: Vec<_> = postings
                .singletons
                .iter()
                .filter_map(|(&i, ts)| (within(ts, s, end).len() >= params.threshold).then_some(i))
                .collect();
            let right_items: Vec<_> = postings
                .singletons
                .iter()
                .filter_map(|(&i, ts)| (!within(ts, s, end).is_empty()).then_some(i))
                .collect();
            search(&left_items, &right_items, limit, |pattern| {
                let left = postings.for_items(&pattern.0, &mut metrics);
                let right = postings.for_items(&pattern.1, &mut metrics);
                let frequent = witnesses(within(&left, s, end), within(&right, s, end), params)
                    .take(params.threshold)
                    .count()
                    == params.threshold;
                if frequent {
                    append(results.entry(pattern.clone()).or_default(), s, s);
                }
                frequent
            });
        }
    }
    Ok(results
        .into_iter()
        .map(|(key, ranges)| record(key, ranges, params))
        .collect())
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn external_localization_counts_shared_witness_and_never_grows_candidates() {
        let data = [vec![1, 1], vec![1], vec![1], vec![2]];
        let p = RangeParameters::new(3, 3, 1, 3);
        assert_eq!(
            localize_candidates(&data, &p, [(vec![1, 1], vec![2]), (vec![1], vec![2])]).unwrap(),
            vec![record((vec![1], vec![2]), vec![(0, 0)], &p)]
        );
        assert!(localize_candidates(&data, &p, []).unwrap().is_empty());
        assert_eq!(
            localize_candidates(&data, &p, [(vec![], vec![2])]),
            Err(Error::EmptyCandidateSide)
        );
    }

    #[test]
    fn one_consequent_supports_three_antecedents() {
        let input = [vec![1, 1], vec![1], vec![1], vec![2]];
        let p = RangeParameters::new(3, 3, 1, 3);
        let expected = vec![record((vec![1], vec![2]), vec![(0, 0)], &p)];
        for method in [Method::WindowApriori, Method::GlobalLocalize] {
            assert_eq!(mine(&input, &p, method).unwrap(), expected);
        }
    }

    #[test]
    fn fixed_tag_restores_original_coverage_with_extreme_item_ids() {
        let input = [
            vec![i64::MIN],
            vec![i64::MAX],
            vec![],
            vec![i64::MIN],
            vec![i64::MAX],
        ];
        let p = RangeParameters::new(2, 1, 1, 1);
        let expected = vec![record(
            (vec![i64::MIN], vec![i64::MAX]),
            vec![(0, 0), (2, 3)],
            &p,
        )];
        for method in [
            Method::WindowApriori,
            Method::GlobalLocalize,
            Method::FixedTag,
        ] {
            assert_eq!(mine(&input, &p, method).unwrap(), expected);
        }
    }

    #[test]
    fn comparators_validate_even_empty_inputs() {
        for method in [
            Method::WindowApriori,
            Method::GlobalLocalize,
            Method::FixedTag,
        ] {
            assert_eq!(
                mine(&[], &RangeParameters::new(1, 0, 0, 0), method),
                Err(Error::InvalidThreshold)
            );
        }
    }

    #[test]
    fn fixed_tag_rejects_range_lags() {
        assert_eq!(
            mine(&[], &RangeParameters::new(1, 1, 0, 1), Method::FixedTag),
            Err(Error::InvalidLagRange)
        );
    }
}
