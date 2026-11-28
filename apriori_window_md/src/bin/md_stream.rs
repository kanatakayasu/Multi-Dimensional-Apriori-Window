//! Line-by-line TSV streaming input; emits confirmed intervals as JSON Lines.
use std::collections::HashMap;
use std::error::Error;
use std::fs::File;
use std::io::{self, BufRead, BufReader, Write};

use apriori_window_md::md_apriori::MdNDParams;
use apriori_window_md::streaming::{ConfirmedInterval, MdStreamMiner};

const USAGE: &str = "md_stream --input PATH|- (--window-span W,... | --window BINS,...) --threshold N --scan-interval BINS [--bin-size F,...]\nClosed spans W correspond to B=W+1 bins. No pattern-length cap. Input: time and spatial coordinates separated by tabs, then comma-separated items. Rows must be ordered by time bin. Output: JSON Lines.";

fn emit(output: Vec<ConfirmedInterval>, writer: &mut impl Write) -> Result<(), Box<dyn Error>> {
    for row in output {
        serde_json::to_writer(&mut *writer, &row)?;
        writeln!(writer)?;
    }
    writer.flush()?;
    Ok(())
}

fn run() -> Result<(), Box<dyn Error>> {
    let mut args = std::env::args().skip(1);
    let mut options = HashMap::new();
    while let Some(key) = args.next() {
        if key == "--help" || key == "-h" {
            println!("{USAGE}");
            return Ok(());
        }
        if ![
            "--input",
            "--window",
            "--window-span",
            "--threshold",
            "--scan-interval",
            "--bin-size",
        ]
        .contains(&key.as_str())
        {
            return Err(format!("unknown option: {key}").into());
        }
        let value = args
            .next()
            .ok_or_else(|| format!("missing value for {key}"))?;
        if options.insert(key.clone(), value).is_some() {
            return Err(format!("duplicate option: {key}").into());
        }
    }
    let required = |key: &str| {
        options
            .get(key)
            .ok_or_else(|| format!("missing {key}\n{USAGE}"))
    };
    if options.contains_key("--window") && options.contains_key("--window-span") {
        return Err("choose only one of --window and --window-span".into());
    }
    let span_mode = options.contains_key("--window-span");
    let windows: Vec<usize> = required(if span_mode {
        "--window-span"
    } else {
        "--window"
    })?
    .split(',')
    .map(str::parse)
    .collect::<Result<_, _>>()?;
    let windows = if span_mode {
        apriori_window_md::window::bins_from_spans(&windows)?
    } else {
        windows
    };
    let bin_sizes = match options.get("--bin-size") {
        Some(value) => value
            .split(',')
            .map(str::parse)
            .collect::<Result<Vec<f64>, _>>()?,
        None => vec![1.0; windows.len()],
    };
    let dimensions = windows.len();
    let params = MdNDParams {
        window_bins: windows,
        bin_sizes,
        threshold: required("--threshold")?.parse()?,
        ..Default::default()
    };
    let delta: usize = required("--scan-interval")?.parse()?;
    if delta == 0 || delta > (i64::MAX / 4) as usize {
        return Err("scan interval must be positive and within index range".into());
    }
    let mut miner = MdStreamMiner::new(params)?;
    let input = required("--input")?;
    let reader: Box<dyn BufRead> = if input == "-" {
        Box::new(BufReader::new(io::stdin()))
    } else {
        Box::new(BufReader::new(File::open(input)?))
    };
    let mut output = io::BufWriter::new(io::stdout().lock());
    let mut tick = delta - 1;
    for (index, line) in reader.lines().enumerate() {
        let line = line?;
        if line.trim().is_empty() || line.starts_with('#') {
            continue;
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
            .collect::<Result<Vec<f64>, _>>()?;
        let items = if fields[dimensions].trim().is_empty() {
            Vec::new()
        } else {
            fields[dimensions]
                .split(',')
                .map(|v| v.trim().parse())
                .collect::<Result<Vec<i64>, _>>()?
        };
        let time = miner.time_bin(&coords)?;
        // A later bin proves all rows in earlier bins have arrived. Never scan
        // between transactions sharing a bin, even when delta=1.
        while tick < time {
            emit(miner.advance_watermark(tick)?, &mut output)?;
            tick += delta;
            if miner.buffered_transactions() == 0 && miner.open_components() == 0 && tick < time {
                tick = (time / delta) * delta + delta - 1;
            }
        }
        miner.push(&coords, &items)?;
    }
    emit(miner.finish(), &mut output)
}

fn main() {
    if let Err(error) = run() {
        eprintln!("{error}");
        std::process::exit(1);
    }
}
