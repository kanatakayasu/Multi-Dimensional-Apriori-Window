//! Isolated EX-2 trial or persistent JSONL EX-1 verification worker.

use std::collections::BTreeMap;
use std::error::Error;
use std::fs::File;
use std::io::{self, BufRead, BufReader, BufWriter, Write};
use std::path::PathBuf;
use std::time::Instant;

use apriori_window::lagged::comparators::{mine, Method};
use apriori_window::lagged::experiment::{mine_with_options, MiningOptions, OrdinaryVariant, Variant};
use apriori_window::lagged::{find_dense_cooccurrences, io::read_baskets, RangeParameters};
use serde::Deserialize;
use serde_json::json;

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Trial {
    input: PathBuf,
    params: RangeParameters,
    method: String,
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Check {
    baskets: Vec<Vec<i64>>,
    params: RangeParameters,
    #[serde(default)]
    skip_comparators: bool,
}

fn check_loop() -> Result<(), Box<dyn Error>> {
    let mut output = BufWriter::new(io::stdout().lock());
    for line in io::stdin().lock().lines() {
        let config: Check = serde_json::from_str(&line?)?;
        let mut variants = BTreeMap::new();
        for (name, variant, ordinary_variant) in [
            ("full", Variant::Full, OrdinaryVariant::Full),
            ("left-only", Variant::LeftOnly, OrdinaryVariant::Full),
            ("parent-only", Variant::ParentOnly, OrdinaryVariant::Full),
            ("no-interval", Variant::NoInterval, OrdinaryVariant::Full),
            ("start-scan", Variant::StartScan, OrdinaryVariant::Full),
            (
                "no-interval-no-skip",
                Variant::NoIntervalNoSkip,
                OrdinaryVariant::Full,
            ),
            ("ordinary-naive", Variant::Full, OrdinaryVariant::Naive),
            (
                "ordinary-stride-only",
                Variant::Full,
                OrdinaryVariant::StrideOnly,
            ),
            (
                "ordinary-pruning-only",
                Variant::Full,
                OrdinaryVariant::PruningOnly,
            ),
        ] {
            variants.insert(
                name,
                mine_with_options(
                    &config.baskets,
                    &config.params,
                    MiningOptions {
                        variant,
                        ordinary_variant,
                    },
                )?
                .patterns,
            );
        }
        if !config.skip_comparators {
            for (name, method) in [
                ("window-apriori", Method::WindowApriori),
                ("global-localize", Method::GlobalLocalize),
            ] {
                variants.insert(name, mine(&config.baskets, &config.params, method)?);
            }
            if config.params.min_lag == config.params.max_lag {
                variants.insert(
                    "fixed-tag",
                    mine(&config.baskets, &config.params, Method::FixedTag)?,
                );
            }
        }
        let ordinary = if config.params.max_lag == 0 {
            Some(find_dense_cooccurrences(
                &config.baskets,
                config.params.window_span,
                config.params.threshold,
                None,
            )?)
        } else {
            None
        };
        serde_json::to_writer(
            &mut output,
            &json!({"variants": variants, "ordinary": ordinary}),
        )?;
        output.write_all(b"\n")?;
        output.flush()?;
    }
    Ok(())
}

fn main() -> Result<(), Box<dyn Error>> {
    let whole = Instant::now();
    let args: Vec<_> = std::env::args_os().skip(1).collect();
    rayon::ThreadPoolBuilder::new()
        .num_threads(1)
        .build_global()?;
    if args.len() == 1 && args[0] == "--check" {
        return check_loop();
    }
    if args.len() != 2 {
        return Err("usage: iccde_worker CONFIG.json RESULTS.jsonl | --check".into());
    }
    let config: Trial = serde_json::from_reader(BufReader::new(File::open(&args[0])?))?;
    let output = PathBuf::from(&args[1]);
    let mut baskets = read_baskets(BufReader::new(File::open(&config.input)?))?;
    for basket in &mut baskets {
        basket.sort_unstable();
        basket.dedup();
    }
    let start = Instant::now();
    let (patterns, prepass_seconds) = if config.method == "full" {
        let run = mine_with_options(&baskets, &config.params, MiningOptions::default())?;
        (run.patterns, Some(run.prepass_seconds))
    } else {
        let method: Method = serde_json::from_value(json!(config.method))?;
        (mine(&baskets, &config.params, method)?, None)
    };
    let mining_seconds = start.elapsed().as_secs_f64();
    let mut writer = BufWriter::new(File::create(&output)?);
    for row in &patterns {
        serde_json::to_writer(&mut writer, row)?;
        writer.write_all(b"\n")?;
    }
    writer.flush()?;
    println!(
        "{}",
        json!({
            "mining_seconds": mining_seconds,
            "prepass_seconds": prepass_seconds,
            "worker_wall_seconds": whole.elapsed().as_secs_f64(),
            "patterns": patterns.len(),
            "components": patterns.iter().map(|r| r.dense_start_ranges.len()).sum::<usize>(),
            "input_length": baskets.len(),
            "input_occurrences": baskets.iter().map(Vec::len).sum::<usize>(),
            "output_bytes": std::fs::metadata(output)?.len(),
            "metrics_enabled": cfg!(feature = "experiment-metrics"),
        })
    );
    Ok(())
}
