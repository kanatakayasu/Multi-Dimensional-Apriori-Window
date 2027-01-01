#![cfg(feature = "window-metrics")]
use apriori_window::oned::{find_dense_itemsets, find_dense_itemsets_stride_only, metrics};

#[test]
fn full_computes_each_singleton_only_once() {
    // This binary has one test, isolating the process-wide counters from other tests.
    let input = vec![vec![1]; 80];
    metrics::reset();
    let expected = find_dense_itemsets_stride_only(&input, 10, 2, usize::MAX);
    let once = metrics::window_evaluations().unwrap();
    metrics::reset();
    let full = find_dense_itemsets(&input, 10, 2, usize::MAX);
    assert_eq!(full, expected);
    assert!(once > 0);
    assert_eq!(metrics::window_evaluations(), Some(once));
}
