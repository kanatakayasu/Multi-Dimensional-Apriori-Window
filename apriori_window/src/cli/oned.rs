use std::io::{BufRead, Write};
use std::path::PathBuf;

use clap::Parser;
use serde::Serialize;

use super::{emit, input, output, write_results, Result};
use crate::common::baskets::read_baskets;
use crate::oned::{find_dense_itemsets, StreamMiner};

#[derive(Parser)]
pub struct Args {
    /// One basket per line; empty lines preserve positions. '-' reads stdin.
    #[arg(long)]
    input: PathBuf,
    /// Closed window span W >= 1; [s,s+W] includes W+1 positions.
    #[arg(long)]
    window_span: i64,
    /// Positive minimum occurrence count per window.
    #[arg(long)]
    threshold: usize,
    /// Optional maximum itemset size; omitted means no cap.
    #[arg(long)]
    max_length: Option<usize>,
    /// Enable stateful streaming and scan every N positions (N > 0).
    #[arg(long)]
    scan_interval: Option<usize>,
    /// JSONL output file; omitted writes stdout.
    #[arg(long)]
    output: Option<PathBuf>,
}

#[derive(Serialize)]
struct Record {
    pattern: Vec<i64>,
    intervals: Vec<(i64, i64)>,
}

pub fn run(args: Args) -> Result {
    let miner = StreamMiner::new(args.window_span, args.threshold, args.max_length)?;
    if let Some(delta) = args.scan_interval {
        if delta == 0 {
            return Err("scan interval must be positive".into());
        }
        return stream(
            miner,
            delta,
            input(&args.input)?,
            output(args.output.as_deref())?,
        );
    }
    let baskets = read_baskets(input(&args.input)?)?;
    args.window_span
        .checked_add(i64::try_from(baskets.len())?)
        .ok_or("window span plus input length exceeds signed coordinates")?;
    let results = find_dense_itemsets(
        &baskets,
        args.window_span,
        args.threshold,
        args.max_length.unwrap_or(usize::MAX),
    );
    let mut rows: Vec<_> = results
        .into_iter()
        .map(|(pattern, intervals)| Record { pattern, intervals })
        .collect();
    rows.sort_by(|a, b| a.pattern.cmp(&b.pattern));
    write_results(&rows, args.output.as_deref())
}

/// Common streaming loop used by both `aw 1d` and `aw_stream`.
pub fn stream(
    mut miner: StreamMiner,
    delta: usize,
    reader: impl BufRead,
    mut writer: impl Write,
) -> Result {
    if delta == 0 {
        return Err("scan interval must be positive".into());
    }
    let mut since_scan = 0;
    for (index, line) in reader.lines().enumerate() {
        let line = line?;
        let row: Vec<i64> = line
            .split_whitespace()
            .map(str::parse)
            .collect::<std::result::Result<_, _>>()
            .map_err(|err| format!("line {}: {err}", index + 1))?;
        miner.push(&row)?;
        since_scan += 1;
        if since_scan == delta {
            emit(&miner.scan()?, &mut writer)?;
            since_scan = 0;
        }
    }
    emit(&miner.finish(), &mut writer)
}
