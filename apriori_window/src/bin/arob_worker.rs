//! One reproducible AROB measurement per process. Input: JSON configuration.
use std::collections::BTreeMap;
use std::error::Error;
use std::fs;
use std::io::{BufRead, BufReader};
use std::time::Instant;

use apriori_window::oned::{
    find_dense_itemsets, find_dense_itemsets_naive, find_dense_itemsets_pruning_only,
    find_dense_itemsets_stride_only, StreamMiner,
};
use serde::Deserialize;

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Config {
    mode: String,
    variant: String,
    window: i64,
    threshold: usize,
    delta: Option<usize>,
    max_length: Option<usize>,
    source: Source,
}

#[derive(Deserialize)]
#[serde(tag = "kind", rename_all = "snake_case", deny_unknown_fields)]
enum Source {
    Synthetic {
        t: usize,
        n: usize,
        seed: u64,
        profile: String,
    },
    File {
        path: String,
    },
}

fn input(source: &Source) -> Result<Vec<Vec<i64>>, Box<dyn Error>> {
    match source {
        Source::File { path } => BufReader::new(fs::File::open(path)?)
            .lines()
            .map(|line| {
                Ok(line?
                    .split_whitespace()
                    .map(str::parse)
                    .collect::<Result<Vec<i64>, _>>()?)
            })
            .collect(),
        Source::Synthetic {
            t,
            n,
            seed,
            profile,
        } => {
            if *t == 0 || *n < 4 || *n > *t || !["standard", "ablation"].contains(&profile.as_str())
            {
                return Err("invalid synthetic configuration".into());
            }
            let (length, overlap) = if profile == "ablation" {
                (t / n + 100, 100)
            } else {
                (t / n * 3, 2)
            };
            let step = length.saturating_sub(overlap).max(1);
            let starts: Vec<_> = (0..*n).map(|i| i * step % t).collect();
            let mut state = *seed;
            let mut events = Vec::with_capacity(*t);
            for time in 0..*t {
                let mut row = Vec::new();
                for (item, &start) in starts.iter().enumerate() {
                    let end = (start + length) % t;
                    let dense = if start <= end {
                        time >= start && time < end
                    } else {
                        time >= start || time < end
                    };
                    state = state
                        .wrapping_mul(6364136223846793005)
                        .wrapping_add(1442695040888963407);
                    let uniform = (state >> 11) as f64 / (1u64 << 53) as f64;
                    if uniform < if dense { 0.8 } else { 0.05 } {
                        row.push(item as i64);
                    }
                }
                events.push(row);
            }
            Ok(events)
        }
    }
}

fn run() -> Result<(), Box<dyn Error>> {
    let args: Vec<_> = std::env::args().skip(1).collect();
    if args.len() != 1 {
        return Err("usage: arob_worker CONFIG_JSON".into());
    }
    let config: Config = serde_json::from_slice(&fs::read(&args[0])?)?;
    // The pool is initialized outside timing. The runner fixes RAYON_NUM_THREADS.
    rayon::ThreadPoolBuilder::new().build_global()?;
    let events = input(&config.source)?;
    // Fingerprint exact row contents and boundaries, independently of JSON.
    let mut input_fingerprint = 14695981039346656037u64;
    for row in &events {
        for bytes in std::iter::once((row.len() as u64).to_le_bytes())
            .chain(row.iter().map(|item| item.to_le_bytes()))
        {
            for byte in bytes {
                input_fingerprint ^= u64::from(byte);
                input_fingerprint = input_fingerprint.wrapping_mul(1099511628211);
            }
        }
    }
    let cap = config.max_length.unwrap_or(usize::MAX);
    let _ = StreamMiner::new(config.window, config.threshold, config.max_length)?;
    let mut scans = 0;
    let mut max_buffered = 0;
    let mut max_pending = 0;
    let mut records = Vec::new();
    let started = Instant::now();
    let raw = match config.mode.as_str() {
        "batch" => {
            let miner = match config.variant.as_str() {
                "Naive" => find_dense_itemsets_naive,
                "Stride-only" => find_dense_itemsets_stride_only,
                "Pruning-only" => find_dense_itemsets_pruning_only,
                "Full" => find_dense_itemsets,
                _ => return Err("unknown variant".into()),
            };
            Some(miner(&events, config.window, config.threshold, cap))
        }
        "stream" => {
            if config.variant != "Full" {
                return Err("stream mode uses Full".into());
            }
            let delta = config
                .delta
                .filter(|&x| x > 0)
                .ok_or("positive delta required")?;
            let mut miner = StreamMiner::new(config.window, config.threshold, config.max_length)?;
            for (i, row) in events.iter().enumerate() {
                miner.push(row)?;
                max_buffered = max_buffered.max(miner.buffered_events());
                if (i + 1) % delta == 0 {
                    records.extend(miner.scan()?);
                    scans += 1;
                    max_pending = max_pending.max(miner.open_components());
                    if miner.buffered_events() > config.window as usize {
                        return Err("retention bound violated".into());
                    }
                }
            }
            records.extend(miner.finish());
            None
        }
        _ => return Err("unknown mode".into()),
    };
    let elapsed_ms = started.elapsed().as_secs_f64() * 1000.0;
    // Sorting, cross-check data and JSON serialization are outside timing.
    let mut result: BTreeMap<Vec<i64>, Vec<(i64, i64)>> =
        raw.unwrap_or_default().into_iter().collect();
    let mut delays = Vec::new();
    let mut eof_intervals = 0;
    for row in &records {
        result
            .entry(row.pattern.clone())
            .or_default()
            .push((row.start, row.end));
        if row.end_of_stream {
            eof_intervals += 1;
        } else {
            let delay = row.emitted_at - row.end - 1;
            if delay < 0 || delay >= config.delta.unwrap_or(1) as i64 {
                return Err("invalid confirmation delay".into());
            }
            delays.push(delay);
        }
    }
    for intervals in result.values_mut() {
        intervals.sort_unstable();
        if intervals.windows(2).any(|p| p[0] == p[1]) {
            return Err("duplicate interval output".into());
        }
    }
    let interval_count: usize = result.values().map(Vec::len).sum();
    let multi_patterns = result.keys().filter(|p| p.len() >= 2).count();
    let delay_mean = if delays.is_empty() {
        None
    } else {
        Some(delays.iter().sum::<i64>() as f64 / delays.len() as f64)
    };
    let output = serde_json::json!({
        "elapsed_ms":elapsed_ms,"mode":config.mode,"variant":config.variant,
        "timesteps":events.len(),"patterns":result.len(),"multi_patterns":multi_patterns,
        "input_fingerprint_fnv1a64":format!("{input_fingerprint:016x}"),
        "intervals":interval_count,"scans":scans,"max_buffered_events":max_buffered,
        "max_open_components":max_pending,"online_intervals":delays.len(),
        "eof_intervals":eof_intervals,"max_confirmation_delay":delays.iter().max(),
        "mean_confirmation_delay":delay_mean,"rayon_threads":rayon::current_num_threads(),
        "result":result.into_iter().collect::<Vec<_>>()
    });
    serde_json::to_writer(std::io::stdout().lock(), &output)?;
    Ok(())
}

fn main() {
    if let Err(err) = run() {
        eprintln!("{err}");
        std::process::exit(1);
    }
}
