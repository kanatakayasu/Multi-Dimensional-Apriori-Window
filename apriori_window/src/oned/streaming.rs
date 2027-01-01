//! Ordered, complete event streams with exact, immutable interval output.
//!
//! Each push supplies one complete timestamp, including empty slots. Scans
//! evaluate only newly observable starts. A closed window has W+1 timestamps;
//! the next W input rows and one unfinished component per pattern are retained.

use std::collections::{BTreeMap, BTreeSet};
use std::fmt;

use serde::{Deserialize, Serialize};

use crate::oned::apriori::find_dense_itemsets_in_start_range;

const COORD_LIMIT: i64 = i64::MAX / 4;

/// One maximal dense-start component expressed as its covered interval.
#[derive(Debug, Clone, PartialEq, Eq, Serialize, Deserialize)]
pub struct ConfirmedInterval {
    /// Sorted, distinct items. Singleton results are included.
    pub pattern: Vec<i64>,
    /// First dense window start.
    pub start: i64,
    /// Last dense window start plus W; different covered intervals may overlap.
    pub end: i64,
    /// Latest received timestamp when this result was emitted.
    pub emitted_at: i64,
    /// True only when confirmation needs the explicit end-of-stream promise.
    pub end_of_stream: bool,
}

/// Invalid configuration, exhausted coordinate range, or use after finish.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct StreamError(pub String);

impl fmt::Display for StreamError {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        self.0.fmt(f)
    }
}
impl std::error::Error for StreamError {}

/// Incremental Apriori-Window with caller-controlled scan scheduling.
///
/// No emitted output or complete input history is retained. Input space is
/// bounded by W plus arrivals since the last scan; pattern state also depends
/// on how many components remain open. Items within one row are deduplicated.
///
/// ```
/// use apriori_window::oned::StreamMiner;
/// let mut miner = StreamMiner::new(2, 2, None)?;
/// for event in [vec![1, 2], vec![1, 2], vec![], vec![]] {
///     miner.push(&event)?;
/// }
/// let output = miner.scan()?;
/// assert_eq!(output.len(), 3); // {1}, {2}, {1,2}
/// assert!(output.iter().all(|r| r.start == 0 && r.end == 2));
/// assert!(miner.scan()?.is_empty());
/// # Ok::<(), apriori_window::oned::StreamError>(())
/// ```
pub struct StreamMiner {
    window: i64,
    threshold: usize,
    max_length: usize,
    buffer: Vec<Vec<i64>>,
    pending: BTreeMap<Vec<i64>, (i64, i64)>,
    received: i64,
    next_left: i64,
    finished: bool,
}

impl StreamMiner {
    /// Construct a miner. `None` means no maximum pattern length.
    ///
    /// # Errors
    /// W and threshold must be positive, W must not exceed i64::MAX/4,
    /// and a supplied maximum length must be positive.
    pub fn new(
        window: i64,
        threshold: usize,
        max_length: Option<usize>,
    ) -> Result<Self, StreamError> {
        if !(1..=COORD_LIMIT).contains(&window) || threshold == 0 || max_length == Some(0) {
            return Err(StreamError(
                "invalid window, threshold, or maximum pattern length".into(),
            ));
        }
        Ok(Self {
            window,
            threshold,
            max_length: max_length.unwrap_or(usize::MAX),
            buffer: Vec::new(),
            pending: BTreeMap::new(),
            received: 0,
            next_left: 0,
            finished: false,
        })
    }

    /// Append the complete item set for the next timestamp, starting from zero.
    /// Use an empty slice for an idle slot. Previously supplied rows are final.
    ///
    /// # Errors
    /// Rejects input after finish and timestamps beyond i64::MAX/4; a rejected
    /// call leaves the miner unchanged.
    pub fn push(&mut self, event: &[i64]) -> Result<(), StreamError> {
        if self.finished || self.received >= COORD_LIMIT {
            return Err(StreamError(
                "finished stream or timestamp limit exceeded".into(),
            ));
        }
        let mut row = event.to_vec();
        row.sort_unstable();
        row.dedup();
        self.buffer.push(row);
        self.received += 1;
        Ok(())
    }

    /// Evaluate all newly fully observed windows and return only closed
    /// components. Repeating a scan without new events returns no duplicates.
    ///
    /// # Errors
    /// Returns an error after finish.
    pub fn scan(&mut self) -> Result<Vec<ConfirmedInterval>, StreamError> {
        if self.finished {
            return Err(StreamError("stream has finished".into()));
        }
        Ok(self.scan_through(self.received - 1 - self.window, false))
    }

    /// Declare the stream complete, treating future timestamps as empty.
    /// Flushes tail components; their covered ends may exceed the final input
    /// timestamp. Repeated calls return an empty result.
    pub fn finish(&mut self) -> Vec<ConfirmedInterval> {
        if self.finished {
            return Vec::new();
        }
        let output = self.scan_through(self.received - 1, true);
        self.finished = true;
        self.buffer.clear();
        output
    }

    /// Retained input rows, excluding emitted records and temporary kernel data.
    pub fn buffered_events(&self) -> usize {
        self.buffer.len()
    }

    /// Unfinished dense-start components currently retained.
    pub fn open_components(&self) -> usize {
        self.pending.len()
    }

    fn scan_through(&mut self, last: i64, eof: bool) -> Vec<ConfirmedInterval> {
        if last < self.next_left {
            return Vec::new();
        }
        let mut blocks: BTreeMap<_, _> = find_dense_itemsets_in_start_range(
            &self.buffer,
            self.window,
            self.threshold,
            self.max_length,
            Some((0, last - self.next_left)),
        )
        .into_iter()
        .collect();
        // Patterns absent from the new result still have to close old state.
        let keys: BTreeSet<_> = self.pending.keys().chain(blocks.keys()).cloned().collect();
        let mut output = Vec::new();
        for pattern in keys {
            let mut current = self.pending.remove(&pattern);
            for (local_start, local_end) in blocks.remove(&pattern).unwrap_or_default() {
                let start = local_start + self.next_left;
                let end = local_end - self.window + self.next_left;
                if let Some((first, previous_end)) = current {
                    if start == previous_end + 1 {
                        current = Some((first, end));
                        continue;
                    }
                    output.push(self.record(&pattern, (first, previous_end), eof));
                }
                current = Some((start, end));
            }
            if let Some(block) = current {
                if block.1 < last || eof {
                    output.push(self.record(&pattern, block, eof));
                } else {
                    self.pending.insert(pattern, block);
                }
            }
        }
        let discard = (last + 1 - self.next_left) as usize;
        self.buffer.drain(..discard);
        self.next_left = last + 1;
        output
    }

    fn record(
        &self,
        pattern: &[i64],
        (start, last_dense): (i64, i64),
        eof: bool,
    ) -> ConfirmedInterval {
        let end = last_dense + self.window;
        ConfirmedInterval {
            pattern: pattern.to_vec(),
            start,
            end,
            emitted_at: self.received - 1,
            end_of_stream: eof && end + 1 > self.received - 1,
        }
    }
}
