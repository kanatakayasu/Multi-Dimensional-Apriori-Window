//! Ordinary left prepass, two-sided Apriori and antecedent Scan Stride Skipping.

use std::collections::{BTreeMap, BTreeSet};
use std::rc::Rc;
use std::time::Instant;

use crate::common::{intersect_interval_lists, intersect_sorted_lists};
use serde::{Deserialize, Serialize};

use crate::lagged::experiment::{Metrics, MiningOptions, MiningRun, Variant};
use crate::lagged::ordinary::{dense_itemsets_with_variant, DenseStarts};

macro_rules! count {
    ($metrics:expr, $key:ident, $value:expr) => {
        #[cfg(feature = "experiment-metrics")]
        {
            $metrics.counters.$key += $value as u64;
        }
    };
}

macro_rules! by_size {
    ($metrics:expr, $field:ident, $size:expr) => {
        #[cfg(feature = "experiment-metrics")]
        {
            *$metrics.$field.entry($size).or_default() += 1;
        }
    };
}
use crate::lagged::{Error, Parameters};

/// Inclusive nonnegative lag bounds, shared by every pattern in a mining run.
#[derive(Debug, Clone, Copy, PartialEq, Eq, Serialize, Deserialize)]
pub struct RangeParameters {
    /// Closed span W of the original observation window `[s,s+W]`.
    pub window_span: i64,
    /// Minimum number of qualifying antecedent times inside the window.
    pub threshold: usize,
    /// Inclusive minimum distance from the earlier basket to the later basket.
    pub min_lag: i64,
    /// Inclusive maximum distance; must be at least `min_lag`.
    pub max_lag: i64,
    /// Optional bound on the combined left and right item count; default none.
    pub max_length: Option<usize>,
}

impl RangeParameters {
    /// Construct parameters without a pattern-length cap.
    pub fn new(window_span: i64, threshold: usize, min_lag: i64, max_lag: i64) -> Self {
        Self {
            window_span,
            threshold,
            min_lag,
            max_lag,
            max_length: None,
        }
    }

    pub(crate) fn validate(&self, input_length: usize) -> Result<i64, Error> {
        let length = Parameters {
            window_span: self.window_span,
            threshold: self.threshold,
            lag: self.min_lag,
            max_length: self.max_length,
        }
        .validate(input_length)?;
        if self.max_lag < self.min_lag {
            return Err(Error::InvalidLagRange);
        }
        Ok(length)
    }
}

/// One directed itemset pair, counting each start once across the entire range.
#[derive(Debug, Clone, PartialEq, Eq, Serialize, Deserialize)]
pub struct DenseRangePair {
    /// Sorted, unique earlier-basket requirements; nonempty.
    pub left: Vec<i64>,
    /// Sorted, unique requirements that must share one later basket; nonempty.
    pub right: Vec<i64>,
    /// Inclusive minimum lag specified for this run.
    pub min_lag: i64,
    /// Inclusive maximum lag specified for this run.
    pub max_lag: i64,
    /// Inclusive maximal consecutive components of dense window starts.
    pub dense_start_ranges: Vec<(i64, i64)>,
    /// Original-window coverage `[a,b+W]`, without clipping or joining gaps.
    pub intervals: Vec<(i64, i64)>,
}

type Ranges = Vec<(i64, i64)>;
type Pattern = (Vec<i64>, Vec<i64>);
type Level = BTreeMap<Pattern, Ranges>;

pub(crate) struct Postings {
    pub(crate) singletons: BTreeMap<i64, Rc<Vec<i64>>>,
    itemsets: BTreeMap<Vec<i64>, Rc<Vec<i64>>>,
}

impl Postings {
    pub(crate) fn new(baskets: &[Vec<i64>]) -> Self {
        let mut singletons: BTreeMap<i64, Vec<i64>> = BTreeMap::new();
        for (time, basket) in baskets.iter().enumerate() {
            for item in basket.iter().copied().collect::<BTreeSet<_>>() {
                // The input length has already been checked against i64::MAX.
                singletons.entry(item).or_default().push(time as i64);
            }
        }
        let singletons: BTreeMap<_, _> = singletons
            .into_iter()
            .map(|(item, times)| (item, Rc::new(times)))
            .collect();
        let itemsets = singletons
            .iter()
            .map(|(&item, times)| (vec![item], Rc::clone(times)))
            .collect();
        Self {
            singletons,
            itemsets,
        }
    }

    pub(crate) fn for_items(&mut self, items: &[i64], _metrics: &mut Metrics) -> Rc<Vec<i64>> {
        if let Some(times) = self.itemsets.get(items) {
            count!(_metrics, cache_hits, 1);
            return Rc::clone(times);
        }
        count!(_metrics, cache_misses, 1);
        let sources: Option<Vec<_>> = items
            .iter()
            .map(|item| self.singletons.get(item).map(Rc::as_ref))
            .collect();
        let times = Rc::new(sources.map_or_else(Vec::new, |mut lists| {
            lists.sort_unstable_by_key(|list| list.len());
            intersect_sorted_lists(&lists)
        }));
        self.itemsets.insert(items.to_vec(), Rc::clone(&times));
        times
    }
}

fn append_range(ranges: &mut Ranges, lo: i64, hi: i64) {
    if let Some((_, previous_hi)) = ranges.last_mut() {
        if *previous_hi + 1 == lo {
            *previous_hi = hi;
            return;
        }
    }
    ranges.push((lo, hi));
}

// Matching is independent of the observation window. The earliest qualifying
// consequent suffices to decide existence, but only its antecedent is retained.
fn matching_starts(
    left: &[i64],
    right: &[i64],
    params: &RangeParameters,
    _metrics: &mut Metrics,
) -> Vec<i64> {
    let mut result = Vec::new();
    let mut end_index = 0;
    for &start in left {
        count!(_metrics, antecedents_visited, 1);
        // Subtract bounded coordinates instead of adding an arbitrarily large lag.
        while end_index < right.len() && right[end_index] - start < params.min_lag {
            end_index += 1;
            count!(_metrics, consequent_advances, 1);
        }
        let Some(&end) = right.get(end_index) else {
            break;
        };
        if end - start <= params.max_lag {
            count!(_metrics, valid_contributions, 1);
            result.push(start);
        }
    }
    result
}

// The ordinary surplus/deficit rules, with local lag-stage metrics and W=0
// support. Keeping these counters separate avoids changing the 1D prepass count.
fn stride_ranges(
    times: &[i64],
    params: &RangeParameters,
    allowed: &[(i64, i64)],
    _metrics: &mut Metrics,
) -> Ranges {
    let mut result = Vec::new();
    for &(lo, hi) in allowed {
        let mut start = lo;
        while start <= hi {
            count!(_metrics, stride_evaluations, 1);
            let i = times.partition_point(|&t| t < start);
            let j = times.partition_point(|&t| t <= start + params.window_span);
            let support = j - i;
            if support >= params.threshold {
                // At least threshold of the current occurrences remain through end.
                let end = times[j - params.threshold].min(hi);
                append_range(&mut result, start, end);
                count!(_metrics, stride_skipped_starts, end - start);
                start = end + 1;
            } else {
                let deficit = params.threshold - support;
                // Check before adding to avoid overflow for very large thresholds.
                if deficit > times.len() - j {
                    count!(_metrics, stride_skipped_starts, hi - start);
                    break;
                }
                let next = (start + 1).max(times[j + deficit - 1] - params.window_span);
                count!(
                    _metrics,
                    stride_skipped_starts,
                    next.min(hi + 1) - start - 1
                );
                start = next;
            }
        }
    }
    result
}

fn dense_ranges(
    left: &[i64],
    right: &[i64],
    params: &RangeParameters,
    allowed: &[(i64, i64)],
    metrics: &mut Metrics,
) -> Ranges {
    let times = matching_starts(left, right, params, metrics);
    stride_ranges(&times, params, allowed, metrics)
}

fn parents((left, right): &Pattern) -> Vec<Pattern> {
    let mut result = Vec::new();
    if left.len() > 1 {
        for i in 0..left.len() {
            let mut subset = left.clone();
            subset.remove(i);
            result.push((subset, right.clone()));
        }
    }
    if right.len() > 1 {
        for i in 0..right.len() {
            let mut subset = right.clone();
            subset.remove(i);
            result.push((left.clone(), subset));
        }
    }
    result
}

fn candidate_ranges(
    pattern: &Pattern,
    ordinary: Option<&DenseStarts>,
    level: &Level,
    anchors: i64,
    parent_pruning: bool,
    _metrics: &mut Metrics,
) -> Ranges {
    count!(_metrics, generated, 1);
    by_size!(
        _metrics,
        generated_by_size,
        pattern.0.len() + pattern.1.len()
    );
    let mut allowed = vec![(0, anchors - 1)];
    if let Some(index) = ordinary {
        let Some(left_ranges) = index.get(&pattern.0) else {
            count!(_metrics, rejected_left, 1);
            return Vec::new();
        };
        allowed = intersect_interval_lists(&[left_ranges.clone(), allowed]);
    }
    for parent in parents(pattern) {
        let Some(ranges) = level.get(&parent) else {
            count!(_metrics, rejected_missing_parent, 1);
            return Vec::new();
        };
        if parent_pruning {
            allowed = intersect_interval_lists(&[allowed, ranges.clone()]);
        }
        if allowed.is_empty() {
            break;
        }
    }
    if allowed.is_empty() {
        count!(_metrics, rejected_empty_range, 1);
    }
    allowed
}

fn extend_patterns(
    level: &Level,
    left_items: &[i64],
    right_items: &[i64],
    ordinary: Option<&DenseStarts>,
    _metrics: &mut Metrics,
) -> BTreeSet<Pattern> {
    let mut candidates = BTreeSet::new();
    for (left, right) in level.keys() {
        for &item in left_items {
            if left.last().is_some_and(|&last| item > last) {
                let mut extended = left.clone();
                extended.push(item);
                if ordinary.is_none_or(|index| index.contains_key(&extended)) {
                    candidates.insert((extended, right.clone()));
                } else {
                    // Extension attempts, before candidate deduplication.
                    count!(_metrics, rejected_left_extensions, 1);
                }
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
    candidates
}

fn start_scan(
    left: &[i64],
    right: &[i64],
    params: &RangeParameters,
    allowed: &[(i64, i64)],
    _metrics: &mut Metrics,
) -> Ranges {
    let times = matching_starts(left, right, params, _metrics);
    let mut result = Vec::new();
    for &(lo, hi) in allowed {
        for start in lo..=hi {
            count!(_metrics, start_evaluations, 1);
            let support = times.partition_point(|&t| t <= start + params.window_span)
                - times.partition_point(|&t| t < start);
            if support >= params.threshold {
                append_range(&mut result, start, start);
            }
        }
    }
    result
}

fn evaluate(
    pattern: &Pattern,
    allowed: &[(i64, i64)],
    params: &RangeParameters,
    postings: &mut Postings,
    variant: Variant,
    metrics: &mut Metrics,
) -> Ranges {
    count!(metrics, evaluated, 1);
    by_size!(
        metrics,
        evaluated_by_size,
        pattern.0.len() + pattern.1.len()
    );
    count!(metrics, candidate_components, allowed.len());
    count!(
        metrics,
        candidate_starts,
        allowed
            .iter()
            .map(|&(a, b)| (b - a + 1) as u64)
            .sum::<u64>()
    );
    // Always intersect simultaneous itemsets before searching for a witness.
    let left = postings.for_items(&pattern.0, metrics);
    let right = postings.for_items(&pattern.1, metrics);
    count!(metrics, left_posting_lengths, left.len());
    count!(metrics, right_posting_lengths, right.len());
    let ranges = if variant.unit_scan() {
        start_scan(&left, &right, params, allowed, metrics)
    } else {
        dense_ranges(&left, &right, params, allowed, metrics)
    };
    if ranges.is_empty() {
        count!(metrics, rejected_non_dense, 1);
    }
    ranges
}

fn record(pattern: &Pattern, starts: &Ranges, params: &RangeParameters) -> DenseRangePair {
    DenseRangePair {
        left: pattern.0.clone(),
        right: pattern.1.clone(),
        min_lag: params.min_lag,
        max_lag: params.max_lag,
        intervals: starts
            .iter()
            .map(|&(a, b)| (a, b + params.window_span))
            .collect(),
        dense_start_ranges: starts.clone(),
    }
}

/// Find all dense pairs with a completion in the inclusive nonnegative lag range.
///
/// Each start contributes at most once, even if several completions exist.
/// Different starts may share a completion. Both sides are simultaneous sets,
/// only the antecedent must be inside the window, and self-transitions are
/// permitted. Consequents must be observed within the lag bounds. Ordinary
/// Apriori-Window supplies the dense starts of every possible left itemset.
/// Each candidate is restricted to those windows, then
/// to the dense starts of its two-sided parents with the same lag bounds.
/// Dense starts are computed by Scan Stride Skipping on qualifying antecedents,
/// skipping guaranteed dense/sparse starts without enumerating each lag value.
/// Output is sorted by left then right. There is no default pattern-size cap.
/// At `0..0`, this API retains the pair representation. Use
/// [`apriori_window::lagged::find_dense_cooccurrences`] for distinct ordinary itemsets, as the CLI does.
///
/// # Errors
/// Returns [`Error`] for invalid parameters or coordinate overflow.
///
/// # Examples
/// ```
/// use apriori_window::lagged::{find_dense_pairs_in_range, RangeParameters};
/// // One completion supports three distinct starts.
/// let input = vec![vec![1], vec![1], vec![1], vec![2]];
/// let result = find_dense_pairs_in_range(&input, &RangeParameters::new(3, 3, 1, 3))?;
/// assert_eq!(result.len(), 1);
/// assert_eq!(result[0].left, [1]);
/// assert_eq!(result[0].right, [2]);
/// assert_eq!(result[0].dense_start_ranges, [(0, 0)]);
/// # Ok::<(), apriori_window::lagged::Error>(())
/// ```
pub fn find_dense_pairs_in_range(
    baskets: &[Vec<i64>],
    params: &RangeParameters,
) -> Result<Vec<DenseRangePair>, Error> {
    Ok(mine_configured(baskets, params, MiningOptions::default())?.patterns)
}

pub(crate) fn mine_configured(
    baskets: &[Vec<i64>],
    params: &RangeParameters,
    options: MiningOptions,
) -> Result<MiningRun, Error> {
    let length = params.validate(baskets.len())?;
    let mut run = MiningRun::default();
    let mut metrics = Metrics::default();
    if cfg!(feature = "experiment-metrics") {
        run.metrics = Some(Metrics::default());
    }
    if params.min_lag >= length {
        return Ok(run);
    }
    let anchors = length - params.min_lag;
    if params.threshold as u128 > (anchors as u128).min(params.window_span as u128 + 1) {
        return Ok(run);
    }
    let ordinary = if options.variant.left_pruning() {
        let started = Instant::now();
        let index = dense_itemsets_with_variant(
            baskets,
            params.window_span,
            params.threshold,
            params.max_length.map_or(usize::MAX, |limit| limit - 1),
            options.ordinary_variant,
        );
        run.prepass_seconds = started.elapsed().as_secs_f64();
        #[cfg(feature = "experiment-metrics")]
        {
            metrics.ordinary_output = index
                .iter()
                .map(|(items, starts)| crate::lagged::DenseItemset {
                    items: items.clone(),
                    dense_start_ranges: starts.clone(),
                    intervals: starts
                        .iter()
                        .map(|&(a, b)| (a, b + params.window_span))
                        .collect(),
                })
                .collect();
        }
        count!(metrics, ordinary_patterns, index.len());
        count!(
            metrics,
            ordinary_components,
            index.values().map(Vec::len).sum::<usize>()
        );
        count!(
            metrics,
            ordinary_dense_starts,
            index
                .values()
                .flatten()
                .map(|&(a, b)| (b - a + 1) as u64)
                .sum::<u64>()
        );
        Some(index)
    } else {
        None
    };
    if ordinary.as_ref().is_some_and(BTreeMap::is_empty) {
        if cfg!(feature = "experiment-metrics") {
            run.metrics = Some(metrics);
        }
        return Ok(run);
    }
    let mut postings = Postings::new(baskets);
    let left_items: Vec<_> = if let Some(index) = &ordinary {
        index
            .keys()
            .filter_map(|items| (items.len() == 1).then_some(items[0]))
            .collect()
    } else {
        postings
            .singletons
            .iter()
            .filter_map(|(&item, times)| (times.len() >= params.threshold).then_some(item))
            .collect()
    };
    let right_items: Vec<_> = postings
        .singletons
        .iter()
        .filter_map(|(&item, times)| {
            times
                .last()
                .is_some_and(|&t| t >= params.min_lag)
                .then_some(item)
        })
        .collect();
    count!(metrics, base_pairs, left_items.len() * right_items.len());
    let mut level = Level::new();
    for &left in &left_items {
        for &right in &right_items {
            let pattern = (vec![left], vec![right]);
            let allowed = candidate_ranges(
                &pattern,
                ordinary.as_ref(),
                &level,
                anchors,
                options.variant.parent_pruning(),
                &mut metrics,
            );
            if allowed.is_empty() {
                continue;
            }
            let ranges = evaluate(
                &pattern,
                &allowed,
                params,
                &mut postings,
                options.variant,
                &mut metrics,
            );
            if !ranges.is_empty() {
                run.patterns.push(record(&pattern, &ranges, params));
                level.insert(pattern, ranges);
            }
        }
    }
    let limit = params
        .max_length
        .unwrap_or_else(|| postings.singletons.len().saturating_mul(2));
    let mut size = 2;
    while !level.is_empty() && size < limit {
        let candidates = extend_patterns(
            &level,
            &left_items,
            &right_items,
            ordinary.as_ref(),
            &mut metrics,
        );
        let mut next_level = Level::new();
        for pattern in candidates {
            let allowed = candidate_ranges(
                &pattern,
                ordinary.as_ref(),
                &level,
                anchors,
                options.variant.parent_pruning(),
                &mut metrics,
            );
            if allowed.is_empty() {
                continue;
            }
            let ranges = evaluate(
                &pattern,
                &allowed,
                params,
                &mut postings,
                options.variant,
                &mut metrics,
            );
            if !ranges.is_empty() {
                run.patterns.push(record(&pattern, &ranges, params));
                next_level.insert(pattern, ranges);
            }
        }
        level = next_level;
        size += 1;
    }
    run.patterns
        .sort_by(|a, b| a.left.cmp(&b.left).then(a.right.cmp(&b.right)));
    count!(metrics, output_patterns, run.patterns.len());
    count!(
        metrics,
        output_components,
        run.patterns
            .iter()
            .map(|r| r.dense_start_ranges.len())
            .sum::<usize>()
    );
    if cfg!(feature = "experiment-metrics") {
        run.metrics = Some(metrics);
    }
    Ok(run)
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::lagged::ordinary::dense_itemsets;

    #[test]
    fn stride_matches_direct_counts_with_fragmented_candidates() {
        for mask in 0..256 {
            let times: Vec<i64> = (0..8).filter(|t| mask & (1 << t) != 0).collect();
            for allowed in [vec![(0, 7)], vec![(0, 1), (3, 4), (6, 6)]] {
                for width in [0, 1, 4, 16] {
                    for threshold in [1, 2, 3, 9] {
                        let params = RangeParameters::new(width, threshold, 0, 0);
                        let mut expected = Vec::new();
                        for &(lo, hi) in &allowed {
                            for s in lo..=hi {
                                if times.iter().filter(|&&t| s <= t && t <= s + width).count()
                                    >= threshold
                                {
                                    append_range(&mut expected, s, s);
                                }
                            }
                        }
                        assert_eq!(
                            stride_ranges(&times, &params, &allowed, &mut Metrics::default()),
                            expected,
                            "{times:?} {params:?} {allowed:?}"
                        );
                    }
                }
            }
        }
    }

    #[test]
    fn stride_skips_both_dense_and_sparse_starts() {
        let mut metrics = Metrics::default();
        assert_eq!(
            stride_ranges(
                &[100, 101, 102, 103, 104],
                &RangeParameters::new(100, 3, 0, 0),
                &[(0, 104)],
                &mut metrics
            ),
            [(2, 102)]
        );
        #[cfg(feature = "experiment-metrics")]
        {
            assert!(metrics.counters.stride_evaluations < 10);
            assert_eq!(
                metrics.counters.stride_evaluations + metrics.counters.stride_skipped_starts,
                105
            );
            assert_eq!(metrics.counters.distinct_endpoints, 0);
        }
    }

    #[test]
    fn candidates_intersect_the_full_left_prepass_and_all_directed_parents() {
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
        let ordinary = dense_itemsets(&baskets, 4, 2, 2);
        assert_eq!(ordinary.get(&vec![1, 2]), Some(&vec![(3, 6)]));
        let parents = Level::from([
            ((vec![1], vec![3]), vec![(0, 0), (4, 6)]),
            ((vec![2], vec![3]), vec![(0, 0), (4, 6)]),
        ]);
        assert_eq!(
            candidate_ranges(
                &(vec![1, 2], vec![3]),
                Some(&ordinary),
                &parents,
                8,
                true,
                &mut Metrics::default()
            ),
            [(4, 6)]
        );
    }

    #[test]
    fn missing_full_left_or_missing_directed_parent_rejects_candidate_before_matching() {
        let pattern = (vec![1, 2], vec![3]);
        let parents = Level::from([
            ((vec![1], vec![3]), vec![(0, 5)]),
            ((vec![2], vec![3]), vec![(0, 5)]),
        ]);
        let mut ordinary = DenseStarts::from([(vec![1], vec![(0, 5)]), (vec![2], vec![(0, 5)])]);
        assert!(candidate_ranges(
            &pattern,
            Some(&ordinary),
            &parents,
            8,
            true,
            &mut Metrics::default()
        )
        .is_empty());
        ordinary.insert(vec![1, 2], vec![(1, 3)]);
        assert!(candidate_ranges(
            &pattern,
            Some(&ordinary),
            &Level::new(),
            8,
            true,
            &mut Metrics::default()
        )
        .is_empty());
    }
}
