//! Exact dense-pattern miners with shared candidate and interval operations.
//!
//! Use [`oned`] for ordinary event sequences, [`multidim`] for coordinate-based
//! transactions, and [`lagged`] for directed pairs with fixed or bounded lags.
//! The miners retain their distinct window and support definitions.

pub mod common;
pub mod lagged;
pub mod multidim;
pub mod oned;

#[doc(hidden)]
pub mod cli;
