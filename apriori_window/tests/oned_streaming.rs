use std::collections::BTreeMap;

use apriori_window::oned::{find_dense_itemsets, ConfirmedInterval, StreamMiner};

type Results = BTreeMap<Vec<i64>, Vec<(i64, i64)>>;

fn direct(events: &[Vec<i64>], window: usize, threshold: usize) -> Results {
    let mut result = BTreeMap::new();
    for pattern in [vec![1], vec![2], vec![1, 2]] {
        let mut blocks: Vec<(i64, i64)> = Vec::new();
        for left in 0..events.len() {
            let count = events[left..events.len().min(left + window + 1)]
                .iter()
                .filter(|row| pattern.iter().all(|item| row.contains(item)))
                .count();
            if count >= threshold {
                if let Some((_, end)) = blocks.last_mut() {
                    if *end + 1 == left as i64 {
                        *end = left as i64;
                        continue;
                    }
                }
                blocks.push((left as i64, left as i64));
            }
        }
        if !blocks.is_empty() {
            result.insert(
                pattern,
                blocks
                    .into_iter()
                    .map(|(a, b)| (a, b + window as i64))
                    .collect(),
            );
        }
    }
    result
}

fn run(events: &[Vec<i64>], window: i64, threshold: usize, delta: usize) -> Results {
    let mut miner = StreamMiner::new(window, threshold, None).unwrap();
    let mut rows = Vec::new();
    for (i, event) in events.iter().enumerate() {
        miner.push(event).unwrap();
        if (i + 1) % delta == 0 {
            let output = miner.scan().unwrap();
            for row in &output {
                assert!(!row.end_of_stream);
                assert!(row.emitted_at > row.end);
                assert!(row.emitted_at - row.end - 1 < delta as i64);
            }
            rows.extend(output);
            assert!(miner.buffered_events() <= window as usize);
            assert!(miner.scan().unwrap().is_empty());
        }
    }
    rows.extend(miner.finish());
    assert!(miner.finish().is_empty());
    assert_eq!(miner.open_components(), 0);
    assert_eq!(miner.buffered_events(), 0);
    let mut result: Results = BTreeMap::new();
    for row in rows {
        result
            .entry(row.pattern)
            .or_default()
            .push((row.start, row.end));
    }
    for intervals in result.values_mut() {
        intervals.sort_unstable();
        assert!(intervals.windows(2).all(|pair| pair[0] != pair[1]));
    }
    result
}

#[test]
fn exhaustive_small_streams_match_independent_batch_and_full_kernel() {
    let pool = rayon::ThreadPoolBuilder::new()
        .num_threads(1)
        .build()
        .unwrap();
    pool.install(|| {
        for len in 0..=4u32 {
            for mut code in 0..4usize.pow(len) {
                let events: Vec<Vec<i64>> = (0..len)
                    .map(|_| {
                        let mask = code % 4;
                        code /= 4;
                        (1..=2)
                            .filter(|&item| mask & (1 << (item - 1)) != 0)
                            .collect()
                    })
                    .collect();
                for window in [1, 2, 4] {
                    for threshold in [1, 2, 4, 6] {
                        let expected = direct(&events, window, threshold);
                        let batch: Results =
                            find_dense_itemsets(&events, window as i64, threshold, usize::MAX)
                                .into_iter()
                                .collect();
                        assert_eq!(batch, expected);
                        for delta in [1, 2, 3, 9] {
                            assert_eq!(
                                run(&events, window as i64, threshold, delta),
                                expected,
                                "events={events:?} W={window} theta={threshold} delta={delta}"
                            );
                        }
                    }
                }
            }
        }
    });
}

#[test]
fn long_components_survive_chunks_and_absent_patterns_close() {
    let events: Vec<_> = (0..50)
        .map(|i| if i < 25 { vec![1, 1, 2] } else { vec![] })
        .collect();
    for delta in [1, 3, 10, 100] {
        assert_eq!(run(&events, 4, 2, delta), direct(&events, 4, 2));
    }
}

#[test]
fn overlapping_covered_intervals_remain_separate_components() {
    let events = vec![vec![1], vec![1], vec![], vec![], vec![], vec![1], vec![1]];
    assert_eq!(run(&events, 3, 2, 2)[&vec![1]], vec![(0, 3), (3, 8)]);
}

#[test]
fn confirmation_waits_for_the_first_non_dense_window() {
    let mut miner = StreamMiner::new(2, 2, Some(1)).unwrap();
    for row in [vec![1, 2], vec![1, 2], vec![1, 2], vec![]] {
        miner.push(&row).unwrap();
        assert!(miner.scan().unwrap().is_empty());
    }
    miner.push(&[]).unwrap();
    assert_eq!(
        miner.scan().unwrap(),
        vec![
            ConfirmedInterval {
                pattern: vec![1],
                start: 0,
                end: 3,
                emitted_at: 4,
                end_of_stream: false
            },
            ConfirmedInterval {
                pattern: vec![2],
                start: 0,
                end: 3,
                emitted_at: 4,
                end_of_stream: false
            },
        ]
    );
}

#[test]
fn eof_identifies_only_results_requiring_empty_future() {
    let mut miner = StreamMiner::new(2, 1, None).unwrap();
    for row in [vec![1], vec![], vec![], vec![], vec![2]] {
        miner.push(&row).unwrap();
    }
    let rows = miner.finish();
    assert_eq!(
        rows[0],
        ConfirmedInterval {
            pattern: vec![1],
            start: 0,
            end: 2,
            emitted_at: 4,
            end_of_stream: false
        }
    );
    assert_eq!(
        rows[1],
        ConfirmedInterval {
            pattern: vec![2],
            start: 2,
            end: 6,
            emitted_at: 4,
            end_of_stream: true
        }
    );
}

#[test]
fn invalid_configuration_and_use_after_finish_are_rejected() {
    for (w, t, k) in [
        (0, 1, None),
        (1, 0, None),
        (1, 1, Some(0)),
        (i64::MAX, 1, None),
    ] {
        assert!(StreamMiner::new(w, t, k).is_err());
    }
    let mut miner = StreamMiner::new(2, 1, None).unwrap();
    assert!(miner.scan().unwrap().is_empty());
    assert!(miner.finish().is_empty());
    assert!(miner.finish().is_empty());
    assert!(miner.push(&[1]).is_err());
    assert!(miner.scan().is_err());
}
