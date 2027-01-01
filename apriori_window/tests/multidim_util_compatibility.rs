use apriori_window::multidim::util::{
    intersect_interval_lists, intersect_sorted_lists, lower_bound, upper_bound,
};

#[test]
fn bounds_preserve_duplicate_and_empty_slice_semantics() {
    for values in [vec![], vec![1, 1, 3, 8], vec![-3, 0, 0, 1]] {
        for query in -4..=9 {
            assert_eq!(
                lower_bound(&values, query),
                values.iter().filter(|&&v| v < query).count()
            );
            assert_eq!(
                upper_bound(&values, query),
                values.iter().filter(|&&v| v <= query).count()
            );
        }
    }
}

#[test]
fn closed_interval_intersection_retains_touching_endpoints() {
    assert_eq!(
        intersect_interval_lists(&[vec![(1, 3), (8, 10)], vec![(3, 8)]]),
        vec![(3, 3), (8, 8)]
    );
}

#[test]
fn sorted_list_intersection_preserves_existing_md_import_path() {
    let a = vec![1, 2, 3, 8];
    let b = vec![2, 3, 5];
    let c = vec![3, 6];
    assert_eq!(intersect_sorted_lists(&[&a, &b, &c]), vec![3]);
    assert!(intersect_sorted_lists(&[&a, &vec![]]).is_empty());
}
