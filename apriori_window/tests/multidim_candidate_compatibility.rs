//! The public MD candidate API promises sorted, unique joins and subset pruning.
use std::collections::HashSet;

use apriori_window::multidim::md_apriori::{generate_candidates, prune_candidates};

#[test]
fn candidate_order_and_subset_contract_survive_shared_join() {
    let singletons = vec![vec![3], vec![-2], vec![1], vec![3]];
    assert_eq!(
        generate_candidates(&singletons, 2),
        vec![vec![-2, 1], vec![-2, 3], vec![1, 3]]
    );

    // Three joined triples exist, but only one has all immediate parents.
    let pairs = vec![vec![1, 3], vec![-2, 5], vec![-2, 3], vec![-2, 1]];
    let candidates = generate_candidates(&pairs, 3);
    assert_eq!(
        candidates,
        vec![vec![-2, 1, 3], vec![-2, 1, 5], vec![-2, 3, 5]]
    );
    assert_eq!(
        prune_candidates(candidates, &HashSet::from_iter(pairs)),
        vec![vec![-2, 1, 3]]
    );
}
