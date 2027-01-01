//! Exact dense intervals for two nonempty itemsets with a fixed lag or lag range.
//!
//! Each input basket occupies one integer position. An occurrence of `X -> Y`
//! at `t` requires `X` in basket `t` and `Y` in basket `t + lag`. Only `t`
//! must lie inside the closed window `[s, s + window_span]`; the observed
//! consequent may lie beyond its right boundary.
//! Windows may extend beyond the observed stream; unobserved positions are empty.
//! Duplicate items within one basket count once; identical items on opposite
//! sides remain distinct requirements. See `doc/design.md` for the definitions.
//! [`find_dense_pairs_in_range`] allows multiple lags but counts each start once.
//!
//! # Examples
//! ```
//! use apriori_window::lagged::{find_dense_pairs, Parameters};
//! let baskets = vec![vec![1, 3], vec![2], vec![1, 3], vec![2]];
//! let results = find_dense_pairs(&baskets, &Parameters::new(3, 2))?;
//! let pair = results.iter().find(|p| p.left == [1, 3] && p.right == [2]).unwrap();
//! assert_eq!(pair.dense_start_ranges, vec![(0, 0)]);
//! assert_eq!(pair.intervals, vec![(0, 3)]);
//! # Ok::<(), apriori_window::lagged::Error>(())
//! ```

#![deny(missing_docs)]

use serde::{Deserialize, Serialize};
use thiserror::Error;

pub mod comparators;
pub mod experiment;
pub use crate::common::baskets as io;
mod ordinary;
mod range;

pub use ordinary::{find_dense_cooccurrences, DenseItemset};

pub use range::{find_dense_pairs_in_range, DenseRangePair, RangeParameters};

/// Parameters of a single fixed-lag mining run.
#[derive(Debug, Clone, Copy, PartialEq, Eq, Serialize, Deserialize)]
pub struct Parameters {
    /// Closed span W of the original window: `[s, s+W]` has W+1 positions.
    pub window_span: i64,
    /// Minimum number of distinct occurrence starts in one original window.
    pub threshold: usize,
    /// Nonnegative distance from the left basket to the right basket.
    pub lag: i64,
    /// Optional bound on `left.len() + right.len()`; `None` means unlimited.
    pub max_length: Option<usize>,
}

impl Parameters {
    /// Use adjacent positions (`lag = 1`) and no pattern-length bound.
    pub fn new(window_span: i64, threshold: usize) -> Self {
        Self {
            window_span,
            threshold,
            lag: 1,
            max_length: None,
        }
    }

    fn validate(&self, input_length: usize) -> Result<i64, Error> {
        if self.window_span < 0 {
            return Err(Error::InvalidWindowSpan);
        }
        if self.lag < 0 {
            return Err(Error::InvalidLag);
        }
        if self.threshold == 0 {
            return Err(Error::InvalidThreshold);
        }
        if self.max_length.is_some_and(|limit| limit < 2) {
            return Err(Error::InvalidMaxLength);
        }
        let length = i64::try_from(input_length).map_err(|_| Error::CoordinateOverflow)?;
        // Leave room for the solver's increment past the final start as well.
        self.window_span
            .checked_add(length)
            .ok_or(Error::CoordinateOverflow)?;
        Ok(length)
    }
}

/// One canonical directed pair and all its maximal dense-start components.
#[derive(Debug, Clone, PartialEq, Eq, Serialize, Deserialize)]
pub struct DensePair {
    /// Sorted, unique item IDs required in the earlier basket; never empty.
    pub left: Vec<i64>,
    /// Sorted, unique item IDs required in the later basket; never empty.
    pub right: Vec<i64>,
    /// Distance between the two baskets.
    pub lag: i64,
    /// Inclusive maximal components `[a,b]` of dense original-window starts.
    pub dense_start_ranges: Vec<(i64, i64)>,
    /// Corresponding original-window coverage `[a,b+W]`, without clipping.
    /// Components stay separate even when their covered intervals overlap.
    pub intervals: Vec<(i64, i64)>,
}

/// Invalid parameters or input coordinates that cannot be represented safely.
#[derive(Debug, Error, PartialEq, Eq)]
pub enum Error {
    /// An externally supplied directed candidate has an empty side.
    #[error("external candidate sides must be nonempty")]
    EmptyCandidateSide,
    /// Negative original window span.
    #[error("window_span must be nonnegative")]
    InvalidWindowSpan,
    /// A negative lag is outside the supported forward relation.
    #[error("lag must be nonnegative")]
    InvalidLag,
    /// The upper lag bound is smaller than the nonnegative lower bound.
    #[error("max_lag must be >= min_lag (both bounds are inclusive)")]
    InvalidLagRange,
    /// A zero threshold would give an unbounded set of dense starts.
    #[error("threshold must be positive")]
    InvalidThreshold,
    /// Each side of an output pattern must contain at least one item.
    #[error("max_length must be at least 2, or absent for no limit")]
    InvalidMaxLength,
    /// Coordinates, including window ends, exceed signed 64-bit integers.
    #[error("window_span plus input length exceeds signed 64-bit coordinates")]
    CoordinateOverflow,
    /// An ordinary itemset must contain at least one item.
    #[error("max_length must be at least 1, or absent for no limit")]
    InvalidItemsetMaxLength,
}

/// Find all dense directed pairs, sorted lexicographically by left then right.
///
/// Runs ordinary Apriori-Window on the original baskets first, then restricts
/// lag matching to dense windows of the full left itemset and two-sided parents.
/// Only the antecedent must be in the window; every matching start counts once.
/// Lags may exceed W. Empty input or an unattainable threshold yields no result.
/// There is no default pattern-length cap. Results can be exponential.
///
/// At lag 0 this typed pair API still returns pairs. Use
/// [`find_dense_cooccurrences`] for ordinary itemsets without duplicate unions.
/// The CLI automatically selects that representation for lag 0.
///
/// # Errors
/// Returns [`Error`] for invalid parameters or coordinate overflow.
pub fn find_dense_pairs(
    baskets: &[Vec<i64>],
    params: &Parameters,
) -> Result<Vec<DensePair>, Error> {
    let range_params = RangeParameters {
        window_span: params.window_span,
        threshold: params.threshold,
        min_lag: params.lag,
        max_lag: params.lag,
        max_length: params.max_length,
    };
    Ok(find_dense_pairs_in_range(baskets, &range_params)?
        .into_iter()
        .map(|row| DensePair {
            left: row.left,
            right: row.right,
            lag: params.lag,
            dense_start_ranges: row.dense_start_ranges,
            intervals: row.intervals,
        })
        .collect())
}
