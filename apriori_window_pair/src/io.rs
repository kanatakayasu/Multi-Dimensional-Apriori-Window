//! Text input: one basket per line, with empty lines preserving positions.

use std::io::BufRead;
use std::num::ParseIntError;

use thiserror::Error;

/// A text input error, retaining line information for malformed item IDs.
#[derive(Debug, Error)]
pub enum ReadError {
    /// An underlying I/O failure.
    #[error(transparent)]
    Io(#[from] std::io::Error),
    /// An item is not a signed 64-bit integer.
    #[error("line {line}: invalid integer item ID {token:?}: {source}")]
    InvalidItem {
        /// One-based input line.
        line: usize,
        /// Invalid token as written in the input.
        token: String,
        /// Original numeric parse error.
        source: ParseIntError,
    },
}

/// Read whitespace-separated signed integer item IDs, one basket per line.
///
/// Empty lines remain empty baskets. Repeated IDs are allowed and will be
/// deduplicated by the miner. Timestamps are the zero-based line indices.
///
/// # Errors
/// Returns [`ReadError`] for I/O errors or malformed integer IDs.
pub fn read_baskets(reader: impl BufRead) -> Result<Vec<Vec<i64>>, ReadError> {
    reader
        .lines()
        .enumerate()
        .map(|(index, line)| {
            line?
                .split_whitespace()
                .map(|token| {
                    token.parse().map_err(|source| ReadError::InvalidItem {
                        line: index + 1,
                        token: token.to_owned(),
                        source,
                    })
                })
                .collect()
        })
        .collect()
}
