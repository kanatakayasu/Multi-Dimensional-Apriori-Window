# Streaming Apriori-Window

`StreamMiner` implements the AROB closed-window formulation. A window `[l,l+W]`
contains **W+1 timestamps**. Each input row is the complete item set at one
timestamp; repeated items count once and blank rows are retained as empty slots.

## API and output

```rust
let mut miner = apriori_window::oned::StreamMiner::new(24, 14, None)?;
miner.push(&[1, 2])?; // next complete timestamp, beginning at zero
let closed = miner.scan()?;
let tail = miner.finish(); // explicit end of stream; absent future is empty
# Ok::<(), apriori_window::oned::StreamError>(())
```

Call `scan()` after every Δ complete rows. It emits only components whose
following non-dense window is fully observed. A maximal dense-start component
`[a,b]` is represented as `[a,b+W]`. It can be emitted normally when
`b+W+1 <= emitted_at`. Adjacent starts are joined across scans; overlapping
covered intervals belonging to different start components are **not merged**.

Each `ConfirmedInterval` contains `pattern`, `start`, `end`, `emitted_at`, and
`end_of_stream`. The last field means closure depends on the EOF promise, not
merely that `finish()` emitted the record. Tail endpoints may exceed the final
input timestamp. Singletons are included in this API and JSONL output; the
existing pattern CSV exporter continues to omit them.

Repeated scans without new rows and repeated `finish()` calls emit no duplicates.
`push()` and `scan()` after finish return errors. A maximum pattern length is
optional; `None` means complete enumeration without a length cap.

## State and boundaries

- `next_left` is both the next unprocessed start and the absolute timestamp of
  the first retained row.
- A scan at timestamp `s` evaluates `next_left..=s-W`, using the existing Full
  kernel restricted to that domain. Singleton intervals and all higher-order
  candidate intervals use the same domain.
- One pending component per pattern survives between scans. Even a pattern
  absent from the new result must have its pending component closed.
- After a nonempty scan, only W past rows remain. Before the next scan the
  retained input is at most W+Δ rows. This is a bound on live rows, not a claim
  about allocator capacity, temporary mining structures, or total process RSS.
- No emitted history is stored by the miner. An indefinitely dense component
  remains pending; Δ bounds scheduling after closure, not its total duration.

Inputs must already be aggregated and ordered. This API deliberately accepts
whole rows rather than mutable timestamps: represent idle time with empty rows
and merge same-time observations before `push()`. Late corrections are outside
the immutable-output contract.

## CLI

From the repository root:

```sh
cargo build --manifest-path apriori_window/Cargo.toml --release --locked --bin aw_stream
apriori_window/target/release/aw_stream dataset/casas/hh113_0.25h.txt 24 14 24 4
# INPUT W THRESHOLD DELTA [MAX_LENGTH]; use '-' for streaming standard input.
```

Output is JSONL, flushed after every scan. EOF finalizes pending intervals.
`streaming_benchmark` now uses this stateful miner too; its positional interface
is preserved. The repeatable paper experiments use `arob_worker` and
`experiments/run/arob_remeasure.py`; see the reproducibility appendix.

## Independent validation

`apriori_window/python/multidim/arob_streaming_reference.py` enumerates all subsets and
all window starts by direct counts. It uses neither Apriori pruning nor stride
skipping. Rust tests compare the stream to direct enumeration and the existing
batch solver; Python tests compare exact CLI records, including timestamps and
EOF flags, and confirm output arrives before stdin closes.
