//! Emit confirmed intervals as JSONL from ordered item-set lines, including
//! empty lines. Usage: aw_stream INPUT_OR_DASH W THRESHOLD DELTA [MAX_LENGTH]
use std::error::Error;
use std::fs::File;
use std::io::{self, BufRead, BufReader, BufWriter, Write};

use apriori_window_1d::{ConfirmedInterval, StreamMiner};

fn emit(writer: &mut impl Write, rows: Vec<ConfirmedInterval>) -> Result<(), Box<dyn Error>> {
    for row in rows {
        serde_json::to_writer(&mut *writer, &row)?;
        writeln!(writer)?;
    }
    writer.flush()?;
    Ok(())
}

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
    let mut miner = StreamMiner::new(args[1].parse()?, args[2].parse()?, cap)?;
    let reader: Box<dyn BufRead> = if args[0] == "-" {
        Box::new(BufReader::new(io::stdin()))
    } else {
        Box::new(BufReader::new(File::open(&args[0])?))
    };
    let mut writer = BufWriter::new(io::stdout().lock());
    let mut since_scan = 0;
    for (index, line) in reader.lines().enumerate() {
        let line = line?;
        let row: Vec<i64> = line
            .split_whitespace()
            .map(str::parse)
            .collect::<Result<_, _>>()
            .map_err(|err| format!("line {}: {err}", index + 1))?;
        miner.push(&row)?;
        since_scan += 1;
        if since_scan == delta {
            emit(&mut writer, miner.scan()?)?;
            since_scan = 0;
        }
    }
    emit(&mut writer, miner.finish())
}

fn main() {
    if let Err(err) = run() {
        eprintln!("{err}");
        std::process::exit(1);
    }
}
