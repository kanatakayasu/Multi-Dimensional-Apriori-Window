//! Emit confirmed intervals as JSONL from ordered item-set lines, including
//! empty lines. Usage: aw_stream INPUT_OR_DASH W THRESHOLD DELTA [MAX_LENGTH]
use std::error::Error;
use std::fs::File;
use std::io::{self, BufRead, BufReader, BufWriter};

use apriori_window::oned::StreamMiner;

fn run() -> Result<(), Box<dyn Error>> {
    let args: Vec<_> = std::env::args().skip(1).collect();
    if !(4..=5).contains(&args.len()) {
        return Err("usage: aw_stream INPUT_OR_DASH W THRESHOLD DELTA [MAX_LENGTH]".into());
    }
    let delta: usize = args[3].parse()?;
    if delta == 0 {
        return Err("DELTA must be positive".into());
    }
    let cap = args.get(4).map(|x| x.parse()).transpose()?;
    let miner = StreamMiner::new(args[1].parse()?, args[2].parse()?, cap)?;
    let reader: Box<dyn BufRead> = if args[0] == "-" {
        Box::new(BufReader::new(io::stdin()))
    } else {
        Box::new(BufReader::new(File::open(&args[0])?))
    };
    let writer = BufWriter::new(io::stdout().lock());
    apriori_window::cli::oned::stream(miner, delta, reader, writer)
}

fn main() {
    if let Err(err) = run() {
        eprintln!("{err}");
        std::process::exit(1);
    }
}
