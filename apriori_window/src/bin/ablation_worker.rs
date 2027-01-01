//! One uncapped variant per process. See experiments/run/thesis_ablation.py.
use apriori_window::oned::{
    find_dense_itemsets, find_dense_itemsets_naive, find_dense_itemsets_pruning_only,
    find_dense_itemsets_stride_only, metrics,
};
use std::{collections::BTreeMap, error::Error, fs, time::Instant};

fn run() -> Result<(), Box<dyn Error>> {
    let args: Vec<_> = std::env::args().skip(1).collect();
    if args.len() != 4 {
        return Err("usage: ablation_worker VARIANT INPUT_JSON W THRESHOLD".into());
    }
    let miner = match args[0].as_str() {
        "Naive" => find_dense_itemsets_naive,
        "Stride-only" => find_dense_itemsets_stride_only,
        "Pruning-only" => find_dense_itemsets_pruning_only,
        "Full" => find_dense_itemsets,
        _ => return Err("unknown variant".into()),
    };
    let transactions: Vec<Vec<i64>> = serde_json::from_slice(&fs::read(&args[1])?)?;
    let window: i64 = args[2].parse()?;
    let threshold: usize = args[3].parse()?;
    if window < 1 || threshold < 1 {
        return Err("W and threshold must be positive".into());
    }
    metrics::reset();
    let start = Instant::now();
    let result = miner(&transactions, window, threshold, usize::MAX);
    let elapsed_ms = start.elapsed().as_secs_f64() * 1000.0;
    let result: BTreeMap<_, _> = result
        .into_iter()
        .map(|(p, mut intervals)| {
            intervals.sort_unstable();
            (p, intervals)
        })
        .collect();
    let interval_count: usize = result.values().map(Vec::len).sum();
    let output = serde_json::json!({
        "variant": args[0], "elapsed_ms": elapsed_ms,
        "window_evaluations": metrics::window_evaluations(),
        "patterns": result.len(), "intervals": interval_count,
        "result": result.into_iter().collect::<Vec<_>>(),
    });
    serde_json::to_writer(std::io::stdout().lock(), &output)?;
    Ok(())
}

fn main() {
    if let Err(error) = run() {
        eprintln!("{error}");
        std::process::exit(1);
    }
}
