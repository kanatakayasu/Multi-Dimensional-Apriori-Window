//! Shared primitives, independent of the individual mining modes.

pub mod baskets;
pub mod candidates;
pub mod interval;
pub mod metrics;
pub mod util;

pub use candidates::{generate_candidates, prune_candidates};
pub use interval::{
    compute_dense_intervals_multiset, compute_dense_intervals_naive_with_candidates,
    compute_dense_intervals_with_candidates_multiset,
};
pub use util::{intersect_interval_lists, intersect_sorted_lists, lower_bound, upper_bound};
