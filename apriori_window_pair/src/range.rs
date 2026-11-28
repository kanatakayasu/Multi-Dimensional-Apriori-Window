//! Ordinary left prepass, two-sided Apriori and candidate-restricted sweeps.

use std::collections::{BTreeMap, BTreeSet};
use std::rc::Rc;

use apriori_window_1d::{intersect_interval_lists, intersect_sorted_lists};
use serde::{Deserialize, Serialize};

use crate::ordinary::{dense_itemsets, DenseStarts};
use crate::{Error, Parameters};

/// Inclusive nonnegative lag bounds, shared by every pattern in a mining run.
#[derive(Debug, Clone, Copy, PartialEq, Eq, Serialize, Deserialize)]
pub struct RangeParameters {
    /// Closed span W of the original observation window `[s,s+W]`.
    pub window_span: i64,
    /// Minimum number of distinct starts with a completion inside the window.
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

    fn validate(&self, input_length: usize) -> Result<i64, Error> {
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

struct Postings {
    singletons: BTreeMap<i64, Rc<Vec<i64>>>,
    itemsets: BTreeMap<Vec<i64>, Rc<Vec<i64>>>,
}

impl Postings {
    fn new(baskets: &[Vec<i64>]) -> Self {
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

    fn for_items(&mut self, items: &[i64]) -> Rc<Vec<i64>> {
        if let Some(times) = self.itemsets.get(items) {
            return Rc::clone(times);
        }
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

#[derive(Default)]
struct Changes {
    entering: usize,
    leaving: usize,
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

fn dense_ranges(
    left: &[i64],
    right: &[i64],
    params: &RangeParameters,
    allowed: &[(i64, i64)],
) -> Ranges {
    let mut events: BTreeMap<i64, Changes> = BTreeMap::new();
    let mut end_index = 0;
    let max_lag = params.max_lag.min(params.window_span);
    for &start in left {
        // Subtract bounded timestamps instead of adding a potentially huge lag.
        while end_index < right.len()
            && (right[end_index] < start || right[end_index] - start < params.min_lag)
        {
            end_index += 1;
        }
        let Some(&end) = right.get(end_index) else {
            break;
        };
        if end - start > max_lag {
            continue;
        }
        // Later completions cannot rescue a start when the earliest completion
        // is outside the window. This start contributes once on [end-W,start].
        let lo = (end - params.window_span).max(0);
        let mut i = allowed.partition_point(|&(_, hi)| hi < lo);
        while let Some(&(a, b)) = allowed.get(i) {
            if a > start {
                break;
            }
            events.entry(lo.max(a)).or_default().entering += 1;
            events.entry(start.min(b) + 1).or_default().leaving += 1;
            i += 1;
        }
    }
    let mut result = Vec::new();
    let mut count = 0;
    let mut previous = None;
    for (point, changes) in events {
        if let Some(lo) = previous {
            if count >= params.threshold {
                append_range(&mut result, lo, point - 1);
            }
        }
        // Every clipped interval is nonempty, so departures were active before
        // this point. Apply all changes together, including tied endpoints.
        count -= changes.leaving;
        count += changes.entering;
        previous = Some(point);
    }
    result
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
    ordinary: &DenseStarts,
    level: &Level,
    anchors: i64,
) -> Ranges {
    let Some(left_ranges) = ordinary.get(&pattern.0) else {
        return Vec::new();
    };
    let mut allowed = intersect_interval_lists(&[left_ranges.clone(), vec![(0, anchors - 1)]]);
    for parent in parents(pattern) {
        let Some(ranges) = level.get(&parent) else {
            return Vec::new();
        };
        allowed = intersect_interval_lists(&[allowed, ranges.clone()]);
        if allowed.is_empty() {
            break;
        }
    }
    allowed
}

fn extend_patterns(
    level: &Level,
    left_items: &[i64],
    right_items: &[i64],
    ordinary: &DenseStarts,
) -> BTreeSet<Pattern> {
    let mut candidates = BTreeSet::new();
    for (left, right) in level.keys() {
        for &item in left_items {
            if left.last().is_some_and(|&last| item > last) {
                let mut extended = left.clone();
                extended.push(item);
                if ordinary.contains_key(&extended) {
                    candidates.insert((extended, right.clone()));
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

fn evaluate(
    pattern: &Pattern,
    allowed: &[(i64, i64)],
    params: &RangeParameters,
    postings: &mut Postings,
) -> Ranges {
    // Keep original simultaneous-itemset postings. Intersecting only parent
    // start lists (or their earliest completions) loses the shared witness.
    let left = postings.for_items(&pattern.0);
    let right = postings.for_items(&pattern.1);
    dense_ranges(&left, &right, params, allowed)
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
/// both endpoints must be inside the original window, and self-transitions are
/// permitted. First, ordinary Apriori-Window supplies the dense starts of every
/// possible left itemset. Each candidate is restricted to those windows, then
/// to the dense starts of its two-sided parents with the same lag bounds.
/// Dense starts are computed by sweeping clipped occurrence-interval endpoints,
/// without visiting every observation-window start or every lag value.
/// Output is sorted by left then right. There is no default pattern-size cap.
/// At `0..0`, this API retains the pair representation. Use
/// [`crate::find_dense_cooccurrences`] for distinct ordinary itemsets, as the CLI does.
///
/// # Errors
/// Returns [`Error`] for invalid parameters or coordinate overflow.
///
/// # Examples
/// ```
/// use apriori_window_pair::{find_dense_pairs_in_range, RangeParameters};
/// // One completion supports three distinct starts.
/// let input = vec![vec![1], vec![1], vec![1], vec![2]];
/// let result = find_dense_pairs_in_range(&input, &RangeParameters::new(3, 3, 1, 3))?;
/// assert_eq!(result.len(), 1);
/// assert_eq!(result[0].left, [1]);
/// assert_eq!(result[0].right, [2]);
/// assert_eq!(result[0].dense_start_ranges, [(0, 0)]);
/// # Ok::<(), apriori_window_pair::Error>(())
/// ```
pub fn find_dense_pairs_in_range(
    baskets: &[Vec<i64>],
    params: &RangeParameters,
) -> Result<Vec<DenseRangePair>, Error> {
    let length = params.validate(baskets.len())?;
    if params.min_lag >= length || params.window_span < params.min_lag {
        return Ok(Vec::new());
    }
    let anchors = length - params.min_lag;
    if params.threshold as u128
        > (anchors as u128).min((params.window_span - params.min_lag) as u128 + 1)
    {
        return Ok(Vec::new());
    }
    // Each counted start is a same-window occurrence of the full left itemset.
    // The right side must be nonempty, so reserve one slot in the size bound.
    let left_limit = params.max_length.map_or(usize::MAX, |limit| limit - 1);
    let ordinary = dense_itemsets(baskets, params.window_span, params.threshold, left_limit);
    if ordinary.is_empty() {
        return Ok(Vec::new());
    }
    let left_items: Vec<_> = ordinary
        .keys()
        .filter_map(|items| (items.len() == 1).then_some(items[0]))
        .collect();
    let mut postings = Postings::new(baskets);
    // Consequent event frequency is NOT an upper bound on distinct start count.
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
    let mut level = Level::new();
    let mut results = Vec::new();
    for &left in &left_items {
        for &right in &right_items {
            let pattern = (vec![left], vec![right]);
            let allowed = candidate_ranges(&pattern, &ordinary, &level, anchors);
            if allowed.is_empty() {
                continue;
            }
            let ranges = evaluate(&pattern, &allowed, params, &mut postings);
            if !ranges.is_empty() {
                results.push(record(&pattern, &ranges, params));
                level.insert(pattern, ranges);
            }
        }
    }
    let limit = params
        .max_length
        .unwrap_or_else(|| postings.singletons.len().saturating_mul(2));
    let mut size = 2;
    while !level.is_empty() && size < limit {
        let candidates = extend_patterns(&level, &left_items, &right_items, &ordinary);
        let mut next_level = Level::new();
        for pattern in candidates {
            let allowed = candidate_ranges(&pattern, &ordinary, &level, anchors);
            if allowed.is_empty() {
                continue;
            }
            let ranges = evaluate(&pattern, &allowed, params, &mut postings);
            if !ranges.is_empty() {
                results.push(record(&pattern, &ranges, params));
                next_level.insert(pattern, ranges);
            }
        }
        level = next_level;
        size += 1;
    }
    results.sort_by(|a, b| a.left.cmp(&b.left).then(a.right.cmp(&b.right)));
    Ok(results)
}

#[cfg(test)]
mod tests {
    use super::*;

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
            candidate_ranges(&(vec![1, 2], vec![3]), &ordinary, &parents, 8),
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
        assert!(candidate_ranges(&pattern, &ordinary, &parents, 8).is_empty());
        ordinary.insert(vec![1, 2], vec![(1, 3)]);
        assert!(candidate_ranges(&pattern, &ordinary, &Level::new(), 8).is_empty());
    }
}
