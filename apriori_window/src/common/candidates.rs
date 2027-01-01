//! Apriori joins and immediate-subset pruning shared by the miners.
use itertools::Itertools;
use std::collections::HashSet;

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
