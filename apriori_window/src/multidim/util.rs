//! Shared sorted-list and closed-interval operations.
//!
//! Keep the existing `apriori_window::multidim::util` API while using the same
//! implementation as the 1D and lagged miners.

pub use crate::common::{
    intersect_interval_lists, intersect_sorted_lists, lower_bound, upper_bound,
};
