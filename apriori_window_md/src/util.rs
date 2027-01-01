//! Shared sorted-list and closed-interval operations.
//!
//! Keep the existing `apriori_window_md::util` API while using the same
//! implementation as the 1D and lagged miners.

pub use apriori_window_1d::{
    intersect_interval_lists, intersect_sorted_lists, lower_bound, upper_bound,
};
