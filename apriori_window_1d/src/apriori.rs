use std::collections::{HashMap, HashSet};

use itertools::Itertools;
use rayon::prelude::*;

use crate::interval::{
    compute_dense_intervals, compute_dense_intervals_naive,
    compute_dense_intervals_naive_with_candidates, compute_dense_intervals_with_candidates,
    dense_start_ranges,
};
use crate::util::{intersect_interval_lists, intersect_sorted_lists};

pub fn compute_item_timestamps_map(transactions: &[Vec<i64>]) -> HashMap<i64, Vec<i64>> {
    let mut item_map: HashMap<i64, Vec<i64>> = HashMap::new();
    for (idx, transaction) in transactions.iter().enumerate() {
        let mut seen: HashSet<i64> = HashSet::new();
        for item in transaction.iter() {
            if seen.insert(*item) {
                item_map.entry(*item).or_default().push(idx as i64);
            }
        }
    }
    item_map
}

pub fn generate_candidates(prev_frequents: &[Vec<i64>], k: usize) -> Vec<Vec<i64>> {
    let mut prev_sorted = prev_frequents.to_vec();
    prev_sorted.sort();
    let mut candidates: HashSet<Vec<i64>> = HashSet::new();

    for i in 0..prev_sorted.len() {
        for j in (i + 1)..prev_sorted.len() {
            if k > 2 && prev_sorted[i][..k - 2] != prev_sorted[j][..k - 2] {
                break;
            }
            let mut candidate = prev_sorted[i].clone();
            for item in prev_sorted[j].iter() {
                if !candidate.contains(item) {
                    candidate.push(*item);
                }
            }
            candidate.sort();
            if candidate.len() == k {
                candidates.insert(candidate);
            }
        }
    }

    candidates.into_iter().collect()
}

pub fn prune_candidates(
    candidates: Vec<Vec<i64>>,
    prev_frequents_set: &HashSet<Vec<i64>>,
) -> Vec<Vec<i64>> {
    candidates
        .into_iter()
        .filter(|candidate| {
            candidate
                .iter()
                .cloned()
                .combinations(candidate.len() - 1)
                .all(|subset| prev_frequents_set.contains(&subset))
        })
        .collect()
}

/// Naive variant: no stride skipping, no Apriori pruning.
pub fn find_dense_itemsets_naive(
    transactions: &[Vec<i64>],
    window_size: i64,
    threshold: usize,
    max_length: usize,
) -> HashMap<Vec<i64>, Vec<(i64, i64)>> {
    let item_timestamps = compute_item_timestamps_map(transactions);
    let mut frequents: HashMap<Vec<i64>, Vec<(i64, i64)>> = HashMap::new();
    let mut items: Vec<i64> = item_timestamps.keys().cloned().collect();
    items.sort();

    let initial_results: Vec<(i64, Vec<(i64, i64)>)> = items
        .par_iter()
        .map(|item| {
            let timestamps = item_timestamps.get(item).unwrap();
            let intervals = compute_dense_intervals_naive(timestamps, window_size, threshold);
            (*item, intervals)
        })
        .collect();

    let mut current_level: Vec<Vec<i64>> = Vec::new();
    for (item, intervals) in initial_results {
        if !intervals.is_empty() {
            let key = vec![item];
            frequents.insert(key.clone(), intervals);
            current_level.push(key);
        }
    }

    let mut k = 2;
    while !current_level.is_empty() && k <= max_length {
        let candidates = generate_candidates(&current_level, k);
        let prev_set: HashSet<Vec<i64>> = current_level.iter().cloned().collect();
        let candidates = prune_candidates(candidates, &prev_set);

        let candidate_results: Vec<_> = candidates
            .par_iter()
            .map(|candidate| {
                let lists: Vec<&Vec<i64>> = candidate
                    .iter()
                    .map(|item| item_timestamps.get(item).unwrap())
                    .collect();
                let timestamps = intersect_sorted_lists(&lists);
                if timestamps.is_empty() {
                    return (candidate.clone(), Vec::new());
                }
                // No pruning: full range
                let intervals = compute_dense_intervals_naive(&timestamps, window_size, threshold);
                (candidate.clone(), intervals)
            })
            .filter(|(_, intervals)| !intervals.is_empty())
            .collect();

        let mut next_level: Vec<Vec<i64>> = Vec::new();
        for (candidate, intervals) in candidate_results {
            frequents.insert(candidate.clone(), intervals);
            next_level.push(candidate);
        }
        current_level = next_level;
        k += 1;
    }
    frequents
}

/// Stride-only variant: stride skipping enabled, no Apriori pruning.
pub fn find_dense_itemsets_stride_only(
    transactions: &[Vec<i64>],
    window_size: i64,
    threshold: usize,
    max_length: usize,
) -> HashMap<Vec<i64>, Vec<(i64, i64)>> {
    let item_timestamps = compute_item_timestamps_map(transactions);
    let mut frequents: HashMap<Vec<i64>, Vec<(i64, i64)>> = HashMap::new();
    let data_length = transactions.len() as i64;
    let mut items: Vec<i64> = item_timestamps.keys().cloned().collect();
    items.sort();

    let initial_results: Vec<(i64, Vec<(i64, i64)>)> = items
        .par_iter()
        .map(|item| {
            let timestamps = item_timestamps.get(item).unwrap();
            let intervals =
                compute_dense_intervals(timestamps, window_size, threshold, data_length);
            (*item, intervals)
        })
        .collect();

    let mut current_level: Vec<Vec<i64>> = Vec::new();
    for (item, intervals) in initial_results {
        if !intervals.is_empty() {
            let key = vec![item];
            frequents.insert(key.clone(), intervals);
            current_level.push(key);
        }
    }

    let mut k = 2;
    while !current_level.is_empty() && k <= max_length {
        let candidates = generate_candidates(&current_level, k);
        let prev_set: HashSet<Vec<i64>> = current_level.iter().cloned().collect();
        let candidates = prune_candidates(candidates, &prev_set);

        let candidate_results: Vec<_> = candidates
            .par_iter()
            .map(|candidate| {
                let lists: Vec<&Vec<i64>> = candidate
                    .iter()
                    .map(|item| item_timestamps.get(item).unwrap())
                    .collect();
                let timestamps = intersect_sorted_lists(&lists);
                if timestamps.is_empty() {
                    return (candidate.clone(), Vec::new());
                }
                // No pruning: full range; stride enabled via compute_dense_intervals
                let intervals =
                    compute_dense_intervals(&timestamps, window_size, threshold, data_length);
                (candidate.clone(), intervals)
            })
            .filter(|(_, intervals)| !intervals.is_empty())
            .collect();

        let mut next_level: Vec<Vec<i64>> = Vec::new();
        for (candidate, intervals) in candidate_results {
            frequents.insert(candidate.clone(), intervals);
            next_level.push(candidate);
        }
        current_level = next_level;
        k += 1;
    }
    frequents
}

/// Intersect dense starts of every immediate subset, already computed at level k-1.
fn candidate_start_ranges(
    pattern: &[i64],
    frequents: &HashMap<Vec<i64>, Vec<(i64, i64)>>,
    window_size: i64,
) -> Vec<(i64, i64)> {
    let mut sources = Vec::with_capacity(pattern.len());
    for omitted in 0..pattern.len() {
        let subset: Vec<i64> = pattern
            .iter()
            .enumerate()
            .filter_map(|(i, &item)| (i != omitted).then_some(item))
            .collect();
        let Some(intervals) = frequents.get(&subset) else {
            return Vec::new();
        };
        sources.push(dense_start_ranges(intervals, window_size));
    }
    intersect_interval_lists(&sources)
}

/// Pruning-only variant: Apriori pruning enabled, no stride skipping.
pub fn find_dense_itemsets_pruning_only(
    transactions: &[Vec<i64>],
    window_size: i64,
    threshold: usize,
    max_length: usize,
) -> HashMap<Vec<i64>, Vec<(i64, i64)>> {
    let item_timestamps = compute_item_timestamps_map(transactions);
    let mut frequents: HashMap<Vec<i64>, Vec<(i64, i64)>> = HashMap::new();
    let mut items: Vec<i64> = item_timestamps.keys().cloned().collect();
    items.sort();

    // Compute singleton intervals (naive) for pruning
    let initial_results: Vec<(i64, Vec<(i64, i64)>)> = items
        .par_iter()
        .map(|item| {
            let timestamps = item_timestamps.get(item).unwrap();
            let intervals = compute_dense_intervals_naive(timestamps, window_size, threshold);
            (*item, intervals)
        })
        .collect();

    let mut current_level: Vec<Vec<i64>> = Vec::new();
    for (item, intervals) in initial_results {
        if !intervals.is_empty() {
            let key = vec![item];
            frequents.insert(key.clone(), intervals);
            current_level.push(key);
        }
    }

    let mut k = 2;
    while !current_level.is_empty() && k <= max_length {
        let candidates = generate_candidates(&current_level, k);
        let prev_set: HashSet<Vec<i64>> = current_level.iter().cloned().collect();
        let candidates = prune_candidates(candidates, &prev_set);

        let candidate_results: Vec<_> = candidates
            .par_iter()
            .map(|candidate| {
                let allowed_ranges = candidate_start_ranges(candidate, &frequents, window_size);
                if allowed_ranges.is_empty() {
                    return (candidate.clone(), Vec::new());
                }
                let lists: Vec<&Vec<i64>> = candidate
                    .iter()
                    .map(|item| item_timestamps.get(item).unwrap())
                    .collect();
                let timestamps = intersect_sorted_lists(&lists);
                if timestamps.is_empty() {
                    return (candidate.clone(), Vec::new());
                }
                // No stride: naive scan within candidate ranges
                let intervals = compute_dense_intervals_naive_with_candidates(
                    &timestamps,
                    window_size,
                    threshold,
                    &allowed_ranges,
                );
                (candidate.clone(), intervals)
            })
            .filter(|(_, intervals)| !intervals.is_empty())
            .collect();

        let mut next_level: Vec<Vec<i64>> = Vec::new();
        for (candidate, intervals) in candidate_results {
            frequents.insert(candidate.clone(), intervals);
            next_level.push(candidate);
        }
        current_level = next_level;
        k += 1;
    }
    frequents
}

pub fn find_dense_itemsets(
    transactions: &[Vec<i64>],
    window_size: i64,
    threshold: usize,
    max_length: usize,
) -> HashMap<Vec<i64>, Vec<(i64, i64)>> {
    find_dense_itemsets_in_start_range(transactions, window_size, threshold, max_length, None)
}

/// Run the Full kernel on local window starts. Streaming supplies only newly
/// observable starts; `None` preserves the completed-batch padding convention.
pub(crate) fn find_dense_itemsets_in_start_range(
    transactions: &[Vec<i64>],
    window_size: i64,
    threshold: usize,
    max_length: usize,
    domain: Option<(i64, i64)>,
) -> HashMap<Vec<i64>, Vec<(i64, i64)>> {
    let item_timestamps = compute_item_timestamps_map(transactions);
    let mut frequents: HashMap<Vec<i64>, Vec<(i64, i64)>> = HashMap::new();
    let data_length = transactions.len() as i64;

    let mut current_level: Vec<Vec<i64>> = Vec::new();

    let mut items: Vec<i64> = item_timestamps.keys().cloned().collect();
    items.sort();

    // Compute each singleton once; the same result supplies output and subset pruning.
    let initial_results: Vec<(i64, Vec<(i64, i64)>)> = items
        .par_iter()
        .map(|item| {
            let timestamps = &item_timestamps[item];
            let intervals = match domain {
                Some(range) => compute_dense_intervals_with_candidates(
                    timestamps,
                    window_size,
                    threshold,
                    &[range],
                    data_length,
                ),
                None => compute_dense_intervals(timestamps, window_size, threshold, data_length),
            };
            (*item, intervals)
        })
        .collect();

    for (item, intervals) in initial_results {
        if !intervals.is_empty() {
            let key = vec![item];
            frequents.insert(key.clone(), intervals);
            current_level.push(key);
        }
    }

    let mut k = 2;
    while !current_level.is_empty() && k <= max_length {
        let candidates = generate_candidates(&current_level, k);
        let prev_set: HashSet<Vec<i64>> = current_level.iter().cloned().collect();
        let candidates = prune_candidates(candidates, &prev_set);

        let candidate_results: Vec<_> = candidates
            .par_iter()
            .map(|candidate| {
                let allowed_ranges = candidate_start_ranges(candidate, &frequents, window_size);
                if allowed_ranges.is_empty() {
                    return (candidate.clone(), Vec::new());
                }

                let lists: Vec<&Vec<i64>> = candidate
                    .iter()
                    .map(|item| item_timestamps.get(item).expect("item not found"))
                    .collect();
                let timestamps = intersect_sorted_lists(&lists);
                if timestamps.is_empty() {
                    return (candidate.clone(), Vec::new());
                }
                let intervals = compute_dense_intervals_with_candidates(
                    &timestamps,
                    window_size,
                    threshold,
                    &allowed_ranges,
                    data_length,
                );
                (candidate.clone(), intervals)
            })
            .filter(|(_, intervals)| !intervals.is_empty())
            .collect();

        let mut next_level: Vec<Vec<i64>> = Vec::new();
        for (candidate, intervals) in candidate_results {
            frequents.insert(candidate.clone(), intervals);
            next_level.push(candidate);
        }

        current_level = next_level;
        k += 1;
    }

    frequents
}

#[cfg(test)]
mod pruning_tests {
    use super::*;

    #[test]
    fn triple_candidates_use_pairs_instead_of_singletons() {
        let spans = HashMap::from([
            (vec![1], vec![(0, 20)]),
            (vec![2], vec![(0, 20)]),
            (vec![3], vec![(0, 20)]),
            (vec![1, 2], vec![(0, 4)]),
            (vec![1, 3], vec![(8, 12)]),
            (vec![2, 3], vec![(16, 20)]),
        ]);
        assert!(candidate_start_ranges(&[1, 2, 3], &spans, 2).is_empty());
        let mut overlap = spans;
        overlap.insert(vec![1, 2], vec![(5, 9)]);
        overlap.insert(vec![1, 3], vec![(6, 10)]);
        overlap.insert(vec![2, 3], vec![(7, 11)]);
        assert_eq!(
            candidate_start_ranges(&[1, 2, 3], &overlap, 2),
            vec![(7, 7)]
        );
    }
}
