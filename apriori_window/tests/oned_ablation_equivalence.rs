use apriori_window::oned::{
    find_dense_itemsets, find_dense_itemsets_naive, find_dense_itemsets_pruning_only,
    find_dense_itemsets_stride_only,
};

#[test]
fn all_variants_preserve_uncapped_patterns_and_components() {
    for seed in 0..12 {
        let input: Vec<Vec<i64>> = (0..12)
            .map(|t| (1..=4).filter(|i| (t * 7 + i * 3 + seed) % 7 < 4).collect())
            .collect();
        for window in [1, 3, 8] {
            for threshold in [1, 2, 4] {
                let expected = find_dense_itemsets_naive(&input, window, threshold, usize::MAX);
                for miner in [
                    find_dense_itemsets,
                    find_dense_itemsets_pruning_only,
                    find_dense_itemsets_stride_only,
                ] {
                    assert_eq!(
                        miner(&input, window, threshold, usize::MAX),
                        expected,
                        "seed={seed}, W={window}, threshold={threshold}"
                    );
                }
            }
        }
    }
}
