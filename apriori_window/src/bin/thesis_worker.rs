//! Isolated thesis batch/stream worker. A job JSON names input, output and parameters.
use std::error::Error;
use std::fs::File;
use std::io::{BufRead, BufReader, BufWriter, Write};
use std::time::Instant;

use apriori_window::multidim::md_apriori::{find_dense_itemsets_nd, MdNDParams};
use apriori_window::multidim::streaming::{ConfirmedInterval, MdStreamMiner};
use apriori_window::multidim::window::bins_from_spans;
use serde::Deserialize;

#[derive(Deserialize)]
struct Job {
    input: String,
    output: String,
    spans: Vec<usize>,
    threshold: usize,
    mode: String,
    delta: Option<usize>,
}

fn emit(
    rows: Vec<ConfirmedInterval>,
    writer: &mut impl Write,
    count: &mut usize,
) -> Result<(), Box<dyn Error>> {
    for row in rows {
        serde_json::to_writer(&mut *writer, &row)?;
        writeln!(writer)?;
        *count += 1;
    }
    Ok(())
}

fn run() -> Result<(), Box<dyn Error>> {
    let path = std::env::args()
        .nth(1)
        .ok_or("usage: thesis_worker JOB.json")?;
    let job: Job = serde_json::from_reader(File::open(path)?)?;
    let params = MdNDParams {
        bin_sizes: vec![1.0; job.spans.len()],
        window_bins: bins_from_spans(&job.spans)?,
        threshold: job.threshold,
        ..Default::default()
    };
    let mut miner = MdStreamMiner::new(params.clone())?;
    if job.mode != "batch" && job.mode != "stream" {
        return Err("mode must be batch or stream".into());
    }
    let delta = job.delta.unwrap_or(1);
    if delta == 0 || delta > (i64::MAX / 4) as usize {
        return Err("invalid delta".into());
    }
    let mut writer = BufWriter::new(File::create(&job.output)?);
    let reader = BufReader::new(File::open(&job.input)?);
    let mut input = Vec::new();
    let mut tick = delta - 1;
    let mut algorithm_seconds = 0.0;
    let mut count = 0;
    let mut transactions = 0;
    let mut max_buffered = 0;
    let mut max_open = 0;
    for line in reader.lines() {
        let line = line?;
        if line.trim().is_empty() || line.starts_with('#') {
            continue;
        }
        let fields: Vec<_> = line.split('\t').collect();
        if fields.len() != job.spans.len() + 1 {
            return Err("invalid TSV dimensions".into());
        }
        let coords = fields[..job.spans.len()]
            .iter()
            .map(|v| v.parse())
            .collect::<Result<Vec<f64>, _>>()?;
        let items = fields[job.spans.len()]
            .split(',')
            .filter(|s| !s.trim().is_empty())
            .map(|s| s.trim().parse())
            .collect::<Result<Vec<i64>, _>>()?;
        let time = miner.time_bin(&coords)?;
        transactions += 1;
        if job.mode == "batch" {
            input.push((coords, items));
            continue;
        }
        while tick < time {
            let start = Instant::now();
            let rows = miner.advance_watermark(tick)?;
            algorithm_seconds += start.elapsed().as_secs_f64();
            emit(rows, &mut writer, &mut count)?;
            max_open = max_open.max(miner.open_components());
            tick += delta;
            if miner.buffered_transactions() == 0 && miner.open_components() == 0 && tick < time {
                tick = (time / delta) * delta + delta - 1;
            }
        }
        let start = Instant::now();
        miner.push(&coords, &items)?;
        algorithm_seconds += start.elapsed().as_secs_f64();
        max_buffered = max_buffered.max(miner.buffered_transactions());
    }
    let start = Instant::now();
    if job.mode == "batch" {
        let result = find_dense_itemsets_nd(&input, &params);
        algorithm_seconds = start.elapsed().as_secs_f64();
        for (pattern, regions) in result {
            for region in regions {
                for (a, b) in region.intervals {
                    serde_json::to_writer(
                        &mut writer,
                        &serde_json::json!({
                            "pattern": pattern, "spatial_start": region.spatial_start, "start": a, "end": b
                        }),
                    )?;
                    writeln!(writer)?;
                    count += 1;
                }
            }
        }
    } else {
        let rows = miner.finish();
        algorithm_seconds += start.elapsed().as_secs_f64();
        emit(rows, &mut writer, &mut count)?;
    }
    writer.flush()?;
    println!(
        "{}",
        serde_json::json!({"algorithm_seconds": algorithm_seconds, "intervals": count,
        "transactions": transactions, "max_buffered_transactions": max_buffered,
        "max_open_components": max_open, "mode": job.mode})
    );
    Ok(())
}

fn main() {
    if let Err(error) = run() {
        eprintln!("{error}");
        std::process::exit(1);
    }
}
