use std::fs::File;
use std::io::{self, BufReader, BufWriter, Write};
use std::path::PathBuf;
use std::process::ExitCode;

use clap::Parser;
use serde::Serialize;

use apriori_window_pair::{
    find_dense_cooccurrences, find_dense_pairs, find_dense_pairs_in_range, io::read_baskets,
    Parameters, RangeParameters,
};

#[derive(Parser)]
#[command(about = "Exact dense intervals for fixed-lag or lag-range pairs of itemsets")]
struct Args {
    /// Text baskets, one position per line; empty lines preserve empty positions.
    #[arg(long)]
    input: PathBuf,
    /// Closed window span W: [s,s+W] contains W+1 positions.
    #[arg(long)]
    window_span: i64,
    /// Minimum number of occurrences whose two endpoints lie inside the window.
    #[arg(long)]
    threshold: usize,
    /// Nonnegative fixed lag; 0 emits ordinary itemsets. Default: 1.
    #[arg(long, conflicts_with_all = ["min_lag", "max_lag"])]
    lag: Option<i64>,
    /// Inclusive lower lag bound; requires --max-lag and conflicts with --lag.
    #[arg(long, requires = "max_lag", conflicts_with = "lag")]
    min_lag: Option<i64>,
    /// Inclusive upper lag bound; requires --min-lag and conflicts with --lag.
    #[arg(long, requires = "min_lag", conflicts_with = "lag")]
    max_lag: Option<i64>,
    /// Maximum left + right size, or ordinary itemset size at lag 0; unlimited by default.
    #[arg(long)]
    max_length: Option<usize>,
    /// JSONL output file; default stdout.
    #[arg(long)]
    output: Option<PathBuf>,
}

fn write_results<T: Serialize>(
    results: &[T],
    path: Option<PathBuf>,
) -> Result<(), Box<dyn std::error::Error>> {
    let mut output: Box<dyn Write> = match path {
        Some(path) => Box::new(BufWriter::new(File::create(path)?)),
        None => Box::new(BufWriter::new(io::stdout().lock())),
    };
    for result in results {
        serde_json::to_writer(&mut output, result)?;
        writeln!(output)?;
    }
    output.flush()?;
    Ok(())
}

fn run(args: Args) -> Result<(), Box<dyn std::error::Error>> {
    let baskets = read_baskets(BufReader::new(File::open(args.input)?))?;
    if (args.min_lag == Some(0) && args.max_lag == Some(0))
        || (args.min_lag.is_none() && args.max_lag.is_none() && args.lag == Some(0))
    {
        return write_results(
            &find_dense_cooccurrences(&baskets, args.window_span, args.threshold, args.max_length)?,
            args.output,
        );
    }
    match (args.min_lag, args.max_lag) {
        (Some(min_lag), Some(max_lag)) => {
            let params = RangeParameters {
                window_span: args.window_span,
                threshold: args.threshold,
                min_lag,
                max_lag,
                max_length: args.max_length,
            };
            write_results(&find_dense_pairs_in_range(&baskets, &params)?, args.output)
        }
        (None, None) => {
            let params = Parameters {
                window_span: args.window_span,
                threshold: args.threshold,
                lag: args.lag.unwrap_or(1),
                max_length: args.max_length,
            };
            write_results(&find_dense_pairs(&baskets, &params)?, args.output)
        }
        _ => Err("--min-lag and --max-lag must be supplied together".into()),
    }
}

fn main() -> ExitCode {
    match run(Args::parse()) {
        Ok(()) => ExitCode::SUCCESS,
        Err(error) => {
            eprintln!("error: {error}");
            ExitCode::FAILURE
        }
    }
}
