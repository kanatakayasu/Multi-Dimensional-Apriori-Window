use std::io::{BufRead, Write};
use std::path::PathBuf;

use clap::Parser;
use serde::Serialize;

use super::{emit, input, output, write_results, Result};
use crate::multidim::md_apriori::{find_dense_itemsets_nd, MdNDParams};
use crate::multidim::streaming::MdStreamMiner;
use crate::multidim::window::bins_from_spans;

#[derive(Parser)]
pub struct Args {
    /// TSV: coordinates, then comma-separated items. '-' reads stdin.
    #[arg(long)]
    input: PathBuf,
    /// Closed spans W per axis; first (time) span >= 1, others >= 0.
    #[arg(
        long,
        value_delimiter = ',',
        required_unless_present = "window",
        conflicts_with = "window"
    )]
    window_span: Option<Vec<usize>>,
    /// Legacy bin counts B=W+1 per axis; time >= 2, others >= 1.
    #[arg(long, value_delimiter = ',')]
    window: Option<Vec<usize>>,
    /// Positive finite bin sizes per axis; omitted means 1 on every axis.
    #[arg(long, value_delimiter = ',')]
    bin_size: Option<Vec<f64>>,
    /// Positive minimum transaction count per window.
    #[arg(long)]
    threshold: usize,
    /// Optional batch itemset-size cap; streaming is uncapped.
    #[arg(long, conflicts_with = "scan_interval")]
    max_length: Option<usize>,
    /// Stateful streaming, scanning every N time bins; rows must be time ordered.
    #[arg(long)]
    scan_interval: Option<usize>,
    /// Disable time-axis stride skipping for batch ablation.
    #[arg(long, conflicts_with = "scan_interval")]
    no_t_stride: bool,
    /// Disable Apriori interval pruning for batch ablation.
    #[arg(long, conflicts_with = "scan_interval")]
    no_apriori_prune: bool,
    /// JSONL output file; omitted writes stdout.
    #[arg(long)]
    output: Option<PathBuf>,
}

#[derive(Serialize)]
struct Record {
    pattern: Vec<i64>,
    spatial_start: Vec<usize>,
    intervals: Vec<(usize, usize)>,
}

pub fn run(args: Args) -> Result {
    let windows = match args.window_span {
        Some(spans) => bins_from_spans(&spans)?,
        None => args.window.ok_or("supply --window-span or --window")?,
    };
    let dimensions = windows.len();
    let params = MdNDParams {
        window_bins: windows,
        bin_sizes: args.bin_size.unwrap_or_else(|| vec![1.0; dimensions]),
        threshold: args.threshold,
        max_length: args.max_length,
        use_t_stride: !args.no_t_stride,
        use_apriori_prune: !args.no_apriori_prune,
        ..Default::default()
    };
    // Use the same parameter and coordinate contract for both entry points.
    let validator = MdStreamMiner::new(params.clone())?;
    if let Some(delta) = args.scan_interval {
        validate_delta(delta)?;
        return stream(
            validator,
            dimensions,
            delta,
            input(&args.input)?,
            output(args.output.as_deref())?,
        );
    }
    let mut transactions = Vec::new();
    for (index, line) in input(&args.input)?.lines().enumerate() {
        if let Some((coords, items)) = parse_row(&line?, index, dimensions)? {
            validator.time_bin(&coords)?;
            transactions.push((coords, items));
        }
    }
    let results = find_dense_itemsets_nd(&transactions, &params);
    let mut rows = Vec::new();
    for (pattern, regions) in results {
        for region in regions {
            rows.push(Record {
                pattern: pattern.clone(),
                spatial_start: region.spatial_start,
                intervals: region.intervals,
            });
        }
    }
    rows.sort_by(|a, b| (&a.pattern, &a.spatial_start).cmp(&(&b.pattern, &b.spatial_start)));
    write_results(&rows, args.output.as_deref())
}

fn parse_row(line: &str, index: usize, dimensions: usize) -> Result<Option<(Vec<f64>, Vec<i64>)>> {
    if line.trim().is_empty() || line.starts_with('#') {
        return Ok(None);
    }
    let fields: Vec<_> = line.split('\t').collect();
    if fields.len() != dimensions + 1 {
        return Err(format!(
            "line {}: expected {} tab-separated fields",
            index + 1,
            dimensions + 1
        )
        .into());
    }
    let coords = fields[..dimensions]
        .iter()
        .map(|v| v.trim().parse())
        .collect::<std::result::Result<Vec<f64>, _>>()?;
    let items = if fields[dimensions].trim().is_empty() {
        Vec::new()
    } else {
        fields[dimensions]
            .split(',')
            .map(|v| v.trim().parse())
            .collect::<std::result::Result<Vec<i64>, _>>()?
    };
    Ok(Some((coords, items)))
}

fn validate_delta(delta: usize) -> Result {
    if delta == 0 || delta > (i64::MAX / 4) as usize {
        return Err("scan interval must be positive and within index range".into());
    }
    Ok(())
}

/// Shared watermark/EOF loop, also used by the legacy `md_stream` binary.
pub fn stream(
    mut miner: MdStreamMiner,
    dimensions: usize,
    delta: usize,
    reader: impl BufRead,
    mut writer: impl Write,
) -> Result {
    validate_delta(delta)?;
    let mut tick = delta - 1;
    for (index, line) in reader.lines().enumerate() {
        let Some((coords, items)) = parse_row(&line?, index, dimensions)? else {
            continue;
        };
        let time = miner.time_bin(&coords)?;
        // Do not scan between transactions sharing the same time bin.
        while tick < time {
            emit(&miner.advance_watermark(tick)?, &mut writer)?;
            tick += delta;
            if miner.buffered_transactions() == 0 && miner.open_components() == 0 && tick < time {
                tick = (time / delta) * delta + delta - 1;
            }
        }
        miner.push(&coords, &items)?;
    }
    emit(&miner.finish(), &mut writer)
}
