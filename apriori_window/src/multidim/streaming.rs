//! Exact streaming specialization of the multidimensional batch miner.
//!
//! A watermark `s` promises that no more transactions with time bin <= s arrive.
//! Only window starts <= s - (window_bins[0] - 1) are evaluated. Dense-left
//! components stay open across scans until a non-dense start is observed.
//! The batch kernel is rerun on the retained boundary buffer, not all history.

use std::collections::{BTreeMap, BTreeSet};
use std::fmt;

use serde::Serialize;

use crate::multidim::md_apriori::{find_dense_itemsets_nd, MdNDParams};

// Leave headroom for window ends, finalization and integer/float conversions.
const COORD_LIMIT: usize = (i64::MAX / 4) as usize;
type Key = (Vec<i64>, Vec<usize>);
type Block = (usize, usize);

/// An immutable time interval at one spatial origin. Coordinates are bin indices.
#[derive(Debug, Clone, PartialEq, Eq, Serialize)]
pub struct ConfirmedInterval {
    /// Sorted items; co-occurrence always means within the same transaction.
    pub pattern: Vec<i64>,
    /// Spatial window origin (empty for d=1).
    pub spatial_start: Vec<usize>,
    /// First dense window start.
    pub start: usize,
    /// Last dense window start plus the temporal window span.
    pub end: usize,
    /// Watermark when emitted, or latest known time at end of input.
    pub emitted_at: usize,
    /// True when closure relies on the explicit end-of-stream notification.
    pub end_of_stream: bool,
}

/// Invalid parameters, coordinates, input order or watermark protocol.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct StreamError(pub String);

impl fmt::Display for StreamError {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        self.0.fmt(f)
    }
}

impl std::error::Error for StreamError {}

fn invalid(message: &str) -> StreamError {
    StreamError(message.to_owned())
}

/// Maintains the boundary buffer and one open component per pattern/origin.
///
/// The caller controls scan frequency by advancing watermarks, including during
/// idle periods. All rows of a time bin must arrive before finalizing that bin.
/// Emitted intervals are not retained. Buffer memory depends on the number of
/// transactions in the temporal window plus the interval between watermarks,
/// not just the number of bins; open components need separate state.
///
/// ```
/// use apriori_window::multidim::{md_apriori::MdNDParams, streaming::MdStreamMiner};
/// let params = MdNDParams { bin_sizes: vec![1.0, 1.0],
///     window_bins: vec![2, 1], threshold: 2, ..Default::default() };
/// let mut miner = MdStreamMiner::new(params)?;
/// miner.push(&[1.0, 0.0], &[1, 2])?;
/// miner.push(&[1.0, 0.0], &[1, 2])?;
/// assert!(miner.advance_watermark(1)?.is_empty());
/// let closed = miner.advance_watermark(3)?;
/// assert_eq!(closed.len(), 3); // {1}, {2}, {1,2}
/// # Ok::<(), apriori_window::multidim::streaming::StreamError>(())
/// ```
pub struct MdStreamMiner {
    params: MdNDParams,
    buffer: Vec<(Vec<f64>, Vec<i64>)>,
    open: BTreeMap<Key, Block>,
    next_left: usize,
    last_time: Option<usize>,
    watermark: Option<usize>,
    finished: bool,
}

impl MdStreamMiner {
    /// Create a stream using the batch API's bin-count window convention.
    ///
    /// # Errors
    /// Rejects mismatched dimensions, nonpositive/nonfinite bin sizes, zero
    /// thresholds/limits, and temporal windows below two bins (the current
    /// batch interval solver requires a positive span).
    pub fn new(params: MdNDParams) -> Result<Self, StreamError> {
        if params.bin_sizes.is_empty()
            || params.bin_sizes.len() != params.window_bins.len()
            || params.bin_sizes.iter().any(|b| !b.is_finite() || *b <= 0.0)
            || params
                .window_bins
                .iter()
                .any(|&w| w == 0 || w > COORD_LIMIT)
            || params.window_bins[0] < 2
            || params.threshold == 0
            || params.max_length == Some(0)
        {
            return Err(invalid(
                "invalid dimensions, bin sizes, windows, threshold or max_length",
            ));
        }
        Ok(Self {
            params,
            buffer: Vec::new(),
            open: BTreeMap::new(),
            next_left: 0,
            last_time: None,
            watermark: None,
            finished: false,
        })
    }

    /// Validate coordinates and return their discretized temporal bin.
    ///
    /// # Errors
    /// Coordinates must match the configured dimensions, be finite and
    /// nonnegative, and discretize to indices below i64::MAX / 4.
    pub fn time_bin(&self, coords: &[f64]) -> Result<usize, StreamError> {
        if coords.len() != self.params.bin_sizes.len() {
            return Err(invalid("coordinate dimension mismatch"));
        }
        for (&value, &bin) in coords.iter().zip(&self.params.bin_sizes) {
            let index = (value / bin).floor();
            if !value.is_finite() || value < 0.0 || index >= COORD_LIMIT as f64 {
                return Err(invalid(
                    "coordinates must be finite, nonnegative and within index range",
                ));
            }
        }
        Ok((coords[0] / self.params.bin_sizes[0]).floor() as usize)
    }

    /// Add one transaction. Duplicate timestamps and duplicate rows count
    /// separately; duplicate items within a transaction do not.
    ///
    /// # Errors
    /// Rejects invalid coordinates, decreasing time bins, data at/before the
    /// watermark and data after finish. Rejection leaves state unchanged.
    pub fn push(&mut self, coords: &[f64], items: &[i64]) -> Result<(), StreamError> {
        let time = self.time_bin(coords)?;
        if self.finished {
            return Err(invalid("stream has finished"));
        }
        if self.last_time.is_some_and(|last| time < last)
            || self.watermark.is_some_and(|watermark| time <= watermark)
        {
            return Err(invalid("late transaction or decreasing time bin"));
        }
        self.buffer.push((coords.to_vec(), items.to_vec()));
        self.last_time = Some(time);
        Ok(())
    }

    /// Declare that all transactions through `s` (inclusive) have arrived.
    /// Returns only closed components; repeated watermarks emit nothing twice.
    ///
    /// # Errors
    /// Rejects decreasing watermarks, watermarks preceding buffered input,
    /// oversized indices and calls after finish.
    pub fn advance_watermark(&mut self, s: usize) -> Result<Vec<ConfirmedInterval>, StreamError> {
        if self.finished
            || s > COORD_LIMIT * 2
            || self.watermark.is_some_and(|previous| s < previous)
            || self.last_time.is_some_and(|last| s < last)
        {
            return Err(invalid("invalid watermark or finished stream"));
        }
        self.watermark = Some(s);
        let span = self.params.window_bins[0] - 1;
        Ok(match s.checked_sub(span) {
            Some(last) => self.scan(last, s, false),
            None => Vec::new(),
        })
    }

    /// End the stream, treating the absent future as empty, like the batch
    /// solver. Tail intervals may end beyond the last transaction. Idempotent.
    pub fn finish(&mut self) -> Vec<ConfirmedInterval> {
        if self.finished {
            return Vec::new();
        }
        let last = self
            .last_time
            .unwrap_or(0)
            .max(self.next_left.saturating_sub(1));
        let at = self.last_time.unwrap_or(0).max(self.watermark.unwrap_or(0));
        let output = self.scan(last, at, true);
        self.finished = true;
        self.buffer.clear();
        output
    }

    /// Number of retained input transactions, excluding emitted results.
    pub fn buffered_transactions(&self) -> usize {
        self.buffer.len()
    }

    /// Number of components still awaiting a non-dense window or EOF.
    pub fn open_components(&self) -> usize {
        self.open.len()
    }

    fn scan(&mut self, last: usize, at: usize, eof: bool) -> Vec<ConfirmedInterval> {
        let span = self.params.window_bins[0] - 1;
        let mut blocks: BTreeMap<Key, Vec<Block>> = BTreeMap::new();
        if self.next_left <= last && !self.buffer.is_empty() {
            let result = find_dense_itemsets_nd(&self.buffer, &self.params);
            for (pattern, regions) in result {
                for region in regions {
                    let mut clipped: Vec<_> = region
                        .intervals
                        .into_iter()
                        .filter_map(|(a, e)| {
                            let a = a.max(self.next_left);
                            let b = (e - span).min(last);
                            (a <= b).then_some((a, b))
                        })
                        .collect();
                    if !clipped.is_empty() {
                        clipped.sort_unstable();
                        blocks.insert((pattern.clone(), region.spatial_start), clipped);
                    }
                }
            }
        }
        let keys: BTreeSet<_> = self.open.keys().chain(blocks.keys()).cloned().collect();
        let mut output = Vec::new();
        for key in keys {
            let mut current = self.open.remove(&key);
            for (start, end) in blocks.remove(&key).unwrap_or_default() {
                if let Some((first, previous_end)) = current {
                    if start == previous_end + 1 {
                        current = Some((first, end));
                        continue;
                    }
                    output.push(Self::record(&key, (first, previous_end), span, at, eof));
                }
                current = Some((start, end));
            }
            if let Some(block) = current {
                if block.1 < last || eof {
                    output.push(Self::record(&key, block, span, at, eof));
                } else {
                    self.open.insert(key, block);
                }
            }
        }
        self.next_left = self.next_left.max(last + 1);
        let bin_size = self.params.bin_sizes[0];
        let discard = self
            .buffer
            .partition_point(|(c, _)| (c[0] / bin_size).floor() < self.next_left as f64);
        self.buffer.drain(..discard);
        output
    }

    fn record(key: &Key, block: Block, span: usize, at: usize, eof: bool) -> ConfirmedInterval {
        ConfirmedInterval {
            pattern: key.0.clone(),
            spatial_start: key.1.clone(),
            start: block.0,
            end: block.1 + span,
            emitted_at: at,
            end_of_stream: eof,
        }
    }
}
