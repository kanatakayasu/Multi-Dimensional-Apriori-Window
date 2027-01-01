//! Shared command entry points for `aw` and the legacy executable names.

use std::fs::File;
use std::io::{self, BufRead, BufReader, BufWriter, Write};
use std::path::Path;

use clap::{Parser, Subcommand};
use serde::Serialize;

pub mod lagged;
pub mod multidim;
pub mod oned;

pub type Result<T = ()> = std::result::Result<T, Box<dyn std::error::Error>>;

#[derive(Parser)]
#[command(
    name = "aw",
    version,
    about = "Exact dense-pattern mining: 1D, multidimensional and lagged"
)]
pub struct Cli {
    #[command(subcommand)]
    command: Mode,
}

#[derive(Subcommand)]
enum Mode {
    /// Ordinary event baskets, one integer position per line.
    #[command(name = "1d")]
    Oned(oned::Args),
    /// Coordinate-based transactions (tab-separated coordinates and item set).
    Md(multidim::Args),
    /// Directed itemset pairs with fixed or bounded lags.
    #[command(visible_alias = "pair")]
    Lagged(lagged::Args),
}

pub fn run(cli: Cli) -> Result {
    match cli.command {
        Mode::Oned(args) => oned::run(args),
        Mode::Md(args) => multidim::run(args),
        Mode::Lagged(args) => lagged::run(args),
    }
}

pub(crate) fn input(path: &Path) -> Result<Box<dyn BufRead>> {
    Ok(if path == Path::new("-") {
        Box::new(BufReader::new(io::stdin()))
    } else {
        Box::new(BufReader::new(File::open(path)?))
    })
}

pub(crate) fn output(path: Option<&Path>) -> Result<Box<dyn Write>> {
    Ok(match path {
        Some(path) => Box::new(BufWriter::new(File::create(path)?)),
        None => Box::new(BufWriter::new(io::stdout())),
    })
}

pub(crate) fn emit<T: Serialize>(rows: &[T], writer: &mut impl Write) -> Result {
    for row in rows {
        serde_json::to_writer(&mut *writer, row)?;
        writeln!(writer)?;
    }
    // Streaming consumers see each scan before EOF, including when piped.
    writer.flush()?;
    Ok(())
}

pub(crate) fn write_results<T: Serialize>(rows: &[T], path: Option<&Path>) -> Result {
    emit(rows, &mut output(path)?)
}
