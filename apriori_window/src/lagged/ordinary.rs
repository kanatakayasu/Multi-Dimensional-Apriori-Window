//! Ordinary Apriori-Window prepass, retaining dense window-start coordinates.

use std::collections::{BTreeMap, HashMap, HashSet};

use crate::oned::{
    compute_item_timestamps_map, find_dense_itemsets, find_dense_itemsets_naive,
    find_dense_itemsets_pruning_only, find_dense_itemsets_stride_only, generate_candidates,
    intersect_sorted_lists, prune_candidates,
};
use serde::{Deserialize, Serialize};

use crate::lagged::experiment::OrdinaryVariant;
use crate::lagged::{Error, Parameters};

pub(crate) type DenseStarts = BTreeMap<Vec<i64>, Vec<(i64, i64)>>;

/// One ordinary simultaneous itemset and its dense observation windows.
#[derive(Debug, Clone, PartialEq, Eq, Serialize, Deserialize)]
pub struct DenseItemset {
    /// Sorted, unique item IDs; nonempty.
    pub items: Vec<i64>,
    /// Inclusive maximal consecutive components of dense window starts.
    pub dense_start_ranges: Vec<(i64, i64)>,
    /// Original-window coverage `[a,b+W]`, without clipping or joining gaps.
    pub intervals: Vec<(i64, i64)>,
}

/// Find ordinary co-occurrences, including singletons, with no pair duplicates.
///
/// Uses the same prepass as directed mining. `max_length` bounds itemset size
/// (at least 1 if supplied). At lag zero, merging pair sides gives these same
/// itemsets and dense windows. Duplicated IDs within a basket count once.
/// Output is sorted lexicographically by `items`.
///
/// # Errors
/// Returns [`Error`] for invalid parameters or coordinate overflow.
///
/// # Examples
/// ```
/// use apriori_window::lagged::find_dense_cooccurrences;
/// let rows = find_dense_cooccurrences(&[vec![1, 2], vec![1, 2]], 1, 2, None)?;
/// assert_eq!(rows.iter().map(|r| r.items.clone()).collect::<Vec<_>>(),
///            [vec![1], vec![1, 2], vec![2]]);
/// assert!(rows.iter().all(|r| r.dense_start_ranges == [(0, 0)]));
/// # Ok::<(), apriori_window::lagged::Error>(())
/// ```
pub fn find_dense_cooccurrences(
    baskets: &[Vec<i64>],
    window_span: i64,
    threshold: usize,
    max_length: Option<usize>,
) -> Result<Vec<DenseItemset>, Error> {
    Parameters::new(window_span, threshold).validate(baskets.len())?;
    if max_length == Some(0) {
        return Err(Error::InvalidItemsetMaxLength);
    }
    Ok(dense_itemsets(
        baskets,
        window_span,
        threshold,
        max_length.unwrap_or(usize::MAX),
    )
    .into_iter()
    .map(|(items, starts)| DenseItemset {
        items,
        intervals: starts.iter().map(|&(a, b)| (a, b + window_span)).collect(),
        dense_start_ranges: starts,
    })
    .collect())
}

// Callers validate coordinates and parameters before entering the 1D solver.
pub(crate) fn dense_itemsets(
    baskets: &[Vec<i64>],
    window_span: i64,
    threshold: usize,
    max_length: usize,
) -> DenseStarts {
    dense_itemsets_with_variant(
        baskets,
        window_span,
        threshold,
        max_length,
        OrdinaryVariant::Full,
    )
}

pub(crate) fn dense_itemsets_with_variant(
    baskets: &[Vec<i64>],
    window_span: i64,
    threshold: usize,
    max_length: usize,
    variant: OrdinaryVariant,
) -> DenseStarts {
    if threshold as u128 > (baskets.len() as u128).min(window_span as u128 + 1) {
        return DenseStarts::new();
    }
    if window_span == 0 {
        return mine_zero_span(baskets, max_length).into_iter().collect();
    }
    // The existing 1D miner already deduplicates item IDs within each basket.
    let solver = match variant {
        OrdinaryVariant::Full => find_dense_itemsets,
        OrdinaryVariant::Naive => find_dense_itemsets_naive,
        OrdinaryVariant::StrideOnly => find_dense_itemsets_stride_only,
        OrdinaryVariant::PruningOnly => find_dense_itemsets_pruning_only,
    };
    solver(baskets, window_span, threshold, max_length)
        .into_iter()
        .map(|(items, coverage)| {
            let starts = coverage
                .into_iter()
                .map(|(a, end)| (a, end - window_span))
                .collect();
            (items, starts)
        })
        .collect()
}

fn consecutive_ranges(positions: &[i64]) -> Vec<(i64, i64)> {
    let mut ranges: Vec<(i64, i64)> = Vec::new();
    for &position in positions {
        if let Some((_, end)) = ranges.last_mut() {
            if position == *end + 1 {
                *end = position;
                continue;
            }
        }
        ranges.push((position, position));
    }
    ranges
}

fn mine_zero_span(baskets: &[Vec<i64>], max_length: usize) -> HashMap<Vec<i64>, Vec<(i64, i64)>> {
    // The caller has excluded thresholds >1. The existing 1D interval API
    // requires span >=1, so singleton windows use simultaneous postings.
    let postings = compute_item_timestamps_map(baskets);
    let mut results: HashMap<_, _> = postings
        .iter()
        .map(|(&item, positions)| (vec![item], consecutive_ranges(positions)))
        .collect();
    let mut level: Vec<_> = results.keys().cloned().collect();
    let limit = max_length.min(postings.len());
    for size in 2..=limit {
        if level.is_empty() {
            break;
        }
        let previous: HashSet<_> = level.iter().cloned().collect();
        let candidates = prune_candidates(generate_candidates(&level, size), &previous);
        let mut next_level = Vec::new();
        for candidate in candidates {
            let sources: Vec<_> = candidate
                .iter()
                .filter_map(|item| postings.get(item))
                .collect();
            let positions = intersect_sorted_lists(&sources);
            if !positions.is_empty() {
                results.insert(candidate.clone(), consecutive_ranges(&positions));
                next_level.push(candidate);
            }
        }
        level = next_level;
    }
    results
}
