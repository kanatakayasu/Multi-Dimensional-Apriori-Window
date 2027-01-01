//! SPMF POERMH candidate generation plus exact Rust localization.
use std::error::Error;
use std::fs::File;
use std::io::{self, BufRead, BufReader, BufWriter, Write};
use std::path::PathBuf;
use std::process::Command;
use std::time::Instant;

use apriori_window::lagged::comparators::localize_candidates;
use apriori_window::lagged::{io::read_baskets, RangeParameters};
use serde::Deserialize;
use serde_json::json;

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Candidate {
    left: Vec<i64>,
    right: Vec<i64>,
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Check {
    baskets: Vec<Vec<i64>>,
    params: RangeParameters,
    candidates: Vec<Candidate>,
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Trial {
    input: PathBuf,
    params: RangeParameters,
    java: PathBuf,
    class_path: PathBuf,
}

fn main() -> Result<(), Box<dyn Error>> {
    let whole = Instant::now();
    let args: Vec<_> = std::env::args_os().skip(1).collect();
    if args.len() == 1 && args[0] == "--check" {
        let mut out = BufWriter::new(io::stdout().lock());
        for line in io::stdin().lock().lines() {
            let c: Check = serde_json::from_str(&line?)?;
            let rows = localize_candidates(
                &c.baskets,
                &c.params,
                c.candidates.into_iter().map(|r| (r.left, r.right)),
            )?;
            serde_json::to_writer(&mut out, &rows)?;
            out.write_all(b"\n")?;
            out.flush()?;
        }
        return Ok(());
    }
    if args.len() != 2 {
        return Err("usage: poermh_worker CONFIG.json RESULTS.jsonl | --check".into());
    }
    let c: Trial = serde_json::from_reader(BufReader::new(File::open(&args[0])?))?;
    let output = PathBuf::from(&args[1]);
    let mut baskets = read_baskets(BufReader::new(File::open(&c.input)?))?;
    for basket in &mut baskets {
        basket.sort_unstable();
        basket.dedup();
    }
    // Validate before invoking the external process, even for empty input.
    localize_candidates(&baskets, &c.params, [])?;
    let candidates_path = output.with_extension("candidates.jsonl");
    let start = Instant::now();
    let external = Command::new("/usr/bin/time")
        .args(["-l", "-o"])
        .arg(output.with_extension("java-resource.txt"))
        .arg(c.java)
        .args([
            "-Xms32m",
            "-Xmx7g",
            "-XX:+UseSerialGC",
            "-XX:ActiveProcessorCount=1",
            "-cp",
        ])
        .arg(c.class_path)
        .arg("PoermhBridge")
        .arg(&c.input)
        .arg(c.params.threshold.to_string())
        // Only observed lags matter; W no longer limits consequent matching.
        .arg(
            c.params
                .max_lag
                .min(baskets.len().saturating_sub(1) as i64)
                .to_string(),
        )
        .arg((c.params.min_lag == 0).to_string())
        .arg(&candidates_path)
        .output()?;
    let external_process_seconds = start.elapsed().as_secs_f64();
    if !external.status.success() || !external.stderr.is_empty() {
        return Err(format!(
            "POERMH failed: {}",
            String::from_utf8_lossy(&external.stderr)
        )
        .into());
    }
    let native: serde_json::Value = serde_json::from_slice(&external.stdout)?;
    let local_start = Instant::now();
    let candidates = BufReader::new(File::open(&candidates_path)?)
        .lines()
        .map(|line| Ok(serde_json::from_str::<Candidate>(&line?)?))
        .collect::<Result<Vec<_>, Box<dyn Error>>>()?;
    let rows = localize_candidates(
        &baskets,
        &c.params,
        candidates.into_iter().map(|r| (r.left, r.right)),
    )?;
    let localization_seconds = local_start.elapsed().as_secs_f64();
    let mining_seconds = start.elapsed().as_secs_f64();
    let mut out = BufWriter::new(File::create(&output)?);
    for row in &rows {
        serde_json::to_writer(&mut out, row)?;
        out.write_all(b"\n")?;
    }
    out.flush()?;
    println!(
        "{}",
        json!({
            "mining_seconds": mining_seconds, "worker_wall_seconds": whole.elapsed().as_secs_f64(),
            "external_process_seconds": external_process_seconds, "localization_seconds": localization_seconds,
            "native": native, "patterns": rows.len(),
            "components": rows.iter().map(|r| r.dense_start_ranges.len()).sum::<usize>(),
            "input_length": baskets.len(), "input_occurrences": baskets.iter().map(Vec::len).sum::<usize>(),
            "output_bytes": std::fs::metadata(output)?.len(), "metrics_enabled": cfg!(feature="experiment-metrics")
        })
    );
    Ok(())
}
