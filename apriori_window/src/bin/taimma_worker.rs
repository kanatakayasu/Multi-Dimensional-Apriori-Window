//! One isolated TAIMMA batch trial. Read/normalize and write outside mining time.

use std::error::Error;
use std::fs::File;
use std::io::{BufReader, BufWriter, Write};
use std::path::PathBuf;
use std::time::Instant;

use apriori_window::lagged::experiment::{mine_with_options, MiningOptions};
use apriori_window::lagged::{io::read_baskets, RangeParameters};
use serde::Deserialize;
use serde_json::json;

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Config {
    input: PathBuf,
    params: RangeParameters,
    options: MiningOptions,
}

fn write_rows<T: serde::Serialize>(path: &PathBuf, rows: &[T]) -> Result<(), Box<dyn Error>> {
    let mut writer = BufWriter::new(File::create(path)?);
    for row in rows {
        serde_json::to_writer(&mut writer, row)?;
        writer.write_all(b"\n")?;
    }
    writer.flush()?;
    Ok(())
}

fn main() -> Result<(), Box<dyn Error>> {
    let whole = Instant::now();
    let args: Vec<_> = std::env::args_os().skip(1).collect();
    if args.len() != 2 {
        return Err("usage: taimma_worker CONFIG.json RESULTS.jsonl".into());
    }
    let config: Config = serde_json::from_reader(BufReader::new(File::open(&args[0])?))?;
    let output = PathBuf::from(&args[1]);
    let mut baskets = read_baskets(BufReader::new(File::open(&config.input)?))?;
    for basket in &mut baskets {
        basket.sort_unstable();
        basket.dedup();
    }
    // Thread-pool creation is excluded, but all actual prepass work is included.
    rayon::ThreadPoolBuilder::new()
        .num_threads(1)
        .build_global()?;
    apriori_window::oned::metrics::reset();
    let start = Instant::now();
    let run = mine_with_options(&baskets, &config.params, config.options)?;
    let mining_seconds = start.elapsed().as_secs_f64();
    let ordinary_window_evaluations = apriori_window::oned::metrics::window_evaluations();
    write_rows(&output, &run.patterns)?;
    if let Some(metrics) = &run.metrics {
        write_rows(
            &output.with_extension("ordinary.jsonl"),
            &metrics.ordinary_output,
        )?;
    }
    println!(
        "{}",
        json!({
            "mining_seconds": mining_seconds,
            "prepass_seconds": run.prepass_seconds,
            "worker_wall_seconds": whole.elapsed().as_secs_f64(),
            "patterns": run.patterns.len(),
            "components": run.patterns.iter().map(|row| row.dense_start_ranges.len()).sum::<usize>(),
            "input_length": baskets.len(),
            "input_occurrences": baskets.iter().map(Vec::len).sum::<usize>(),
            "output_bytes": std::fs::metadata(&output)?.len(),
            "metrics_enabled": cfg!(feature = "experiment-metrics"),
            "ordinary_window_evaluations": ordinary_window_evaluations,
            "metrics": run.metrics,
        })
    );
    Ok(())
}
