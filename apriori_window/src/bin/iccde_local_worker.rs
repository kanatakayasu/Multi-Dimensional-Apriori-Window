//! Common-language EX-1 worker for Full and declared atomic baseline reconstructions.
//! See paper/3_ICCDE2027/doc/ex1_heatmap_cost_design.md. No ground truth is accepted.
use std::collections::{BTreeMap, BTreeSet};
use std::error::Error;
use std::fs::File;
use std::hash::{Hash, Hasher};
use std::io::{self, BufRead, BufReader, BufWriter, Write};
use std::time::Instant;

use apriori_window::lagged::experiment::{mine_with_options, Metrics, MiningOptions};
use apriori_window::lagged::{DenseRangePair, RangeParameters};
use serde::{Deserialize, Serialize};
use serde_json::json;

type Failure = Box<dyn Error>;

#[derive(Clone, Copy)]
struct Ratio {
    num: u64,
    den: u64,
}
impl Ratio {
    fn parse(s: &str) -> Result<Self, Failure> {
        let (a, b) = s.split_once('/').unwrap_or((s, "1"));
        let r = Self {
            num: a.parse()?,
            den: b.parse()?,
        };
        if r.den == 0 || r.num > r.den {
            return Err("threshold must be in [0,1]".into());
        }
        Ok(r)
    }
    fn accepts(self, count: usize, total: usize) -> bool {
        total > 0 && count as u128 * self.den as u128 >= self.num as u128 * total as u128
    }
}

fn one() -> usize {
    1
}
fn zero() -> String {
    "0".into()
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Query {
    baskets: Vec<Vec<i64>>,
    params: RangeParameters,
    method: String,
    #[serde(default)]
    count_mode: String,
    #[serde(default = "zero")]
    support: String,
    #[serde(default = "zero")]
    confidence: String,
    #[serde(default = "one")]
    minwin: usize,
    #[serde(default = "one")]
    minimum_count: usize,
    #[serde(default = "one")]
    repetitions: usize,
}

#[derive(Default, Serialize)]
struct Counters {
    pattern_candidates: u64,
    period_evaluations: u64,
    position_queries: u64,
    sequence_visits: u64,
}
macro_rules! count {
    ($c:expr, $field:ident, $n:expr) => {
        #[cfg(feature = "experiment-metrics")]
        {
            $c.$field += $n as u64;
        }
    };
}

#[derive(Debug, PartialEq, Eq, Hash, Serialize)]
struct Window {
    start: usize,
    end: usize,
    count: usize,
    antecedent_count: usize,
    denominator: usize,
    #[serde(skip_serializing_if = "Option::is_none")]
    consequent_count: Option<usize>,
    #[serde(skip_serializing_if = "Option::is_none")]
    candidate_start: Option<usize>,
    #[serde(skip_serializing_if = "Option::is_none")]
    candidate_count: Option<usize>,
}
#[derive(Debug, PartialEq, Eq, Hash, Serialize)]
struct Rule {
    left: Vec<i64>,
    right: Vec<i64>,
    windows: Vec<Window>,
}
#[derive(Serialize)]
#[serde(untagged)]
enum Output {
    Proposed(Vec<DenseRangePair>),
    Baseline(Vec<Rule>),
}
impl Output {
    fn signature(&self) -> u64 {
        let mut h = std::collections::hash_map::DefaultHasher::new();
        match self {
            Self::Baseline(rows) => rows.hash(&mut h),
            Self::Proposed(rows) => {
                for r in rows {
                    (
                        &r.left,
                        &r.right,
                        r.min_lag,
                        r.max_lag,
                        &r.dense_start_ranges,
                        &r.intervals,
                    )
                        .hash(&mut h);
                }
            }
        }
        h.finish()
    }
    fn sizes(&self) -> (usize, usize) {
        match self {
            Self::Proposed(rows) => (rows.len(), rows.iter().map(|r| r.intervals.len()).sum()),
            Self::Baseline(rows) => (rows.len(), rows.iter().map(|r| r.windows.len()).sum()),
        }
    }
}
struct Mined {
    output: Output,
    prepass: f64,
    counters: Counters,
    proposed_metrics: Option<Metrics>,
}

fn positions(baskets: &[Vec<i64>]) -> BTreeMap<i64, Vec<usize>> {
    let mut index: BTreeMap<i64, Vec<usize>> = BTreeMap::new();
    for (t, b) in baskets.iter().enumerate() {
        if let Some(&symbol) = b.first() {
            index.entry(symbol).or_default().push(t);
        }
    }
    index
}
fn range_count(p: &[usize], a: usize, b: usize) -> usize {
    p.partition_point(|&t| t < b) - p.partition_point(|&t| t < a)
}

fn forward_windows(p: &[usize], n: usize, minwin: usize, support: Ratio) -> Vec<(usize, usize)> {
    let mut active: Option<(usize, usize)> = None;
    let mut windows = Vec::new();
    for a in (0..n).step_by(minwin) {
        let b = a.saturating_add(minwin).min(n) - 1;
        let start = active.map_or(a, |(s, _)| s);
        if b - start + 1 >= minwin && support.accepts(range_count(p, start, b + 1), b - start + 1) {
            active = Some((start, b));
        } else if let Some(w) = active.take() {
            windows.push(w);
        }
    }
    if let Some(w) = active {
        windows.push(w);
    }
    windows
}

fn ssp(q: &Query, support: Ratio, confidence: Ratio, _c: &mut Counters) -> Vec<Rule> {
    let index = positions(&q.baskets);
    // Multi-symbol simultaneous sets have zero support on this restricted input.
    let periods: BTreeMap<_, _> = index
        .iter()
        .map(|(&x, p)| (x, forward_windows(p, q.baskets.len(), q.minwin, support)))
        .filter(|(_, w)| !w.is_empty())
        .collect();
    let mut result = Vec::new();
    for (&x, wx) in &periods {
        for (&y, wy) in &periods {
            if x == y {
                continue;
            }
            count!(_c, pattern_candidates, 1);
            let intersections: BTreeSet<_> = wx
                .iter()
                .flat_map(|&(a, b)| {
                    wy.iter().filter_map(move |&(s, e)| {
                        let lo = a.max(s);
                        let hi = b.min(e);
                        (lo <= hi && hi - lo + 1 >= q.minwin).then_some((lo, hi))
                    })
                })
                .collect();
            let mut windows = Vec::new();
            let px = &index[&x];
            let py = &index[&y];
            for (a, b) in intersections {
                count!(_c, period_evaluations, 1);
                count!(_c, position_queries, 2);
                let na = range_count(px, a, b + 1);
                let nb = range_count(py, a, b + 1);
                let length = b - a + 1;
                if !support.accepts(na, length) || !support.accepts(nb, length) || na == 0 {
                    continue;
                }
                let count = match q.count_mode.as_str() {
                    "head" => {
                        let j = py.partition_point(|&t| t <= b);
                        if j > 0 && py[j - 1] >= a {
                            range_count(px, a, py[j - 1])
                        } else {
                            0
                        }
                    }
                    "tail" => {
                        let i = px.partition_point(|&t| t < a);
                        if i < px.len() && px[i] <= b {
                            range_count(py, px[i] + 1, b + 1)
                        } else {
                            0
                        }
                    }
                    _ => {
                        let mut pending = false;
                        let mut count = 0;
                        for basket in &q.baskets[a..=b] {
                            count!(_c, sequence_visits, 1);
                            if basket.first() == Some(&y) && pending {
                                count += 1;
                                pending = false;
                            } else if basket.first() == Some(&x) {
                                pending = true;
                            }
                        }
                        count
                    }
                };
                if count >= q.minimum_count
                    && support.accepts(count, length)
                    && confidence.accepts(count, na)
                {
                    windows.push(Window {
                        start: a,
                        end: b,
                        count,
                        antecedent_count: na,
                        denominator: length,
                        consequent_count: Some(nb),
                        candidate_start: None,
                        candidate_count: None,
                    });
                }
            }
            if !windows.is_empty() {
                result.push(Rule {
                    left: vec![x],
                    right: vec![y],
                    windows,
                });
            }
        }
    }
    result
}

fn glsp(q: &Query, support: Ratio, confidence: Ratio, _c: &mut Counters) -> Vec<Rule> {
    let index = positions(&q.baskets);
    let lag = q.params.max_lag as usize;
    let mut result = Vec::new();
    for (&x, px) in &index {
        for (&y, py) in &index {
            count!(_c, pattern_candidates, 1);
            // For a one-symbol locus, its LP-tree leaves are exactly these positions.
            // Prefix sums of predecessor counts answer Section 2.3's sum without
            // scanning the same B positions for every candidate period.
            let mut sums = Vec::with_capacity(py.len() + 1);
            sums.push(0usize);
            let mut sum = 0;
            for &b in py {
                count!(_c, position_queries, 1);
                let n = range_count(px, b.saturating_sub(lag), b);
                sum += if q.count_mode == "pairs-strict" {
                    n
                } else {
                    usize::from(n > 0)
                };
                sums.push(sum);
            }
            let mut windows = Vec::new();
            for (i, &sp) in py.iter().enumerate() {
                let a = sp.saturating_sub(lag);
                for (j, &b) in py.iter().enumerate().skip(i) {
                    count!(_c, period_evaluations, 1);
                    if !support.accepts(j - i + 1, b - sp + 1) {
                        continue;
                    }
                    let count = sums[j + 1] - sums[i];
                    let length = b - a + 1;
                    if count < q.minimum_count || !support.accepts(count, length) {
                        continue;
                    }
                    count!(_c, position_queries, 1);
                    let na = range_count(px, a, b + 1);
                    if !confidence.accepts(count, na) {
                        continue;
                    }
                    windows.push(Window {
                        start: a,
                        end: b,
                        count,
                        antecedent_count: na,
                        denominator: length,
                        consequent_count: None,
                        candidate_start: Some(sp),
                        candidate_count: Some(j - i + 1),
                    });
                }
            }
            if !windows.is_empty() {
                result.push(Rule {
                    left: vec![x],
                    right: vec![y],
                    windows,
                });
            }
        }
    }
    result
}

fn validate(q: &Query) -> Result<(Ratio, Ratio), Failure> {
    if q.baskets.iter().any(|b| b.len() > 1) {
        return Err("common atomic baskets required".into());
    }
    if q.repetitions == 0 || q.minwin == 0 || q.minimum_count == 0 {
        return Err("positive sizes required".into());
    }
    if q.params.min_lag < 0 || q.params.max_lag < q.params.min_lag {
        return Err("invalid lag range".into());
    }
    match q.method.as_str() {
        "full" => {}
        "sspm" if ["nonoverlap", "head", "tail"].contains(&q.count_mode.as_str()) => {}
        "glsp" if ["pairs-strict", "tail-strict"].contains(&q.count_mode.as_str()) => {}
        _ => return Err("unknown method/count interpretation".into()),
    }
    let support = Ratio::parse(&q.support)?;
    let confidence = Ratio::parse(&q.confidence)?;
    if q.method == "sspm" && support.num == 0 {
        return Err("SSPMTW requires positive support".into());
    }
    Ok((support, confidence))
}

fn mine(q: &Query, support: Ratio, confidence: Ratio) -> Result<Mined, Failure> {
    let mut counters = Counters::default();
    if q.method == "full" {
        let r = mine_with_options(&q.baskets, &q.params, MiningOptions::default())?;
        Ok(Mined {
            output: Output::Proposed(r.patterns),
            prepass: r.prepass_seconds,
            counters,
            proposed_metrics: r.metrics,
        })
    } else {
        let r = if q.method == "sspm" {
            ssp(q, support, confidence, &mut counters)
        } else {
            glsp(q, support, confidence, &mut counters)
        };
        Ok(Mined {
            output: Output::Baseline(r),
            prepass: 0.0,
            counters,
            proposed_metrics: None,
        })
    }
}

#[cfg(any(target_os = "macos", target_os = "linux"))]
fn cpu_seconds() -> Result<f64, Failure> {
    extern "C" {
        fn clock() -> std::os::raw::c_long;
    }
    // SAFETY: POSIX clock has no arguments or pointer requirements. Both supported
    // platforms define CLOCKS_PER_SEC as 1,000,000; -1 denotes unavailable timing.
    let ticks = unsafe { clock() };
    if ticks < 0 {
        return Err("process CPU clock unavailable".into());
    }
    Ok(ticks as f64 / 1_000_000.0)
}

fn evaluate(q: &Query) -> Result<(Mined, serde_json::Value), Failure> {
    let (support, confidence) = validate(q)?;
    let mut last = None;
    let mut signature = None;
    let (mut wall, mut cpu, mut prepass) = (0.0, 0.0, 0.0);
    for _ in 0..q.repetitions {
        drop(last.take()); // No previous output or index is reused in mining.
        let cpu_start = cpu_seconds()?;
        let start = Instant::now();
        let r = mine(q, support, confidence)?;
        wall += start.elapsed().as_secs_f64();
        cpu += cpu_seconds()? - cpu_start;
        prepass += r.prepass;
        let current = r.output.signature();
        if signature.is_some_and(|s| s != current) {
            return Err("batch output changed".into());
        }
        signature = Some(current);
        last = Some(r);
    }
    let r = last.ok_or("missing result")?;
    let (patterns, intervals) = r.output.sizes();
    let n = q.repetitions as f64;
    let meta = json!({"mining_seconds":wall/n,"mining_cpu_seconds":cpu/n,
        "batch_mining_seconds":wall,"prepass_seconds":prepass/n,"batch_repetitions":q.repetitions,
        "patterns":patterns,"intervals":intervals,"batch_output_signature":signature,
        "metrics_enabled":cfg!(feature="experiment-metrics"),"counters":r.counters,
        "proposed_metrics":r.proposed_metrics});
    Ok((r, meta))
}

fn main() -> Result<(), Failure> {
    rayon::ThreadPoolBuilder::new()
        .num_threads(1)
        .build_global()?;
    let args: Vec<_> = std::env::args_os().skip(1).collect();
    if args.len() == 1 && args[0] == "--check" {
        let mut writer = BufWriter::new(io::stdout().lock());
        for line in io::stdin().lock().lines() {
            let q: Query = serde_json::from_str(&line?)?;
            let (r, meta) = evaluate(&q)?;
            serde_json::to_writer(
                &mut writer,
                &json!({"patterns":r.output,"measurement":meta}),
            )?;
            writer.write_all(b"\n")?;
            writer.flush()?;
        }
    } else if args.len() == 2 {
        let whole = Instant::now();
        let q: Query = serde_json::from_reader(BufReader::new(File::open(&args[0])?))?;
        let (r, mut meta) = evaluate(&q)?;
        let mut out = BufWriter::new(File::create(&args[1])?);
        serde_json::to_writer(&mut out, &r.output)?;
        out.flush()?;
        meta["worker_wall_seconds"] = json!(whole.elapsed().as_secs_f64());
        println!("{meta}");
    } else {
        return Err("usage: iccde_local_worker CONFIG OUTPUT | --check".into());
    }
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;
    fn query(
        baskets: Vec<Vec<i64>>,
        method: &str,
        mode: &str,
        support: &str,
        confidence: &str,
    ) -> Query {
        Query {
            baskets,
            params: RangeParameters::new(4, 2, 1, 2),
            method: method.into(),
            count_mode: mode.into(),
            support: support.into(),
            confidence: confidence.into(),
            minwin: 5,
            minimum_count: 1,
            repetitions: 1,
        }
    }
    #[test]
    fn published_sspm_table5_counts_and_thresholds() {
        let q = query(
            vec![vec![1], vec![2], vec![1], vec![2], vec![1]],
            "sspm",
            "nonoverlap",
            "2/5",
            "2/3",
        );
        let (s, c) = validate(&q).unwrap();
        let rows = ssp(&q, s, c, &mut Counters::default());
        let w = &rows
            .iter()
            .find(|r| r.left == [1] && r.right == [2])
            .unwrap()
            .windows[0];
        assert_eq!((w.start, w.end, w.count, w.antecedent_count), (0, 4, 2, 3));
    }
    #[test]
    fn glsp_shared_consequent_distinguishes_pairs_and_tail() {
        let mut q = query(
            vec![vec![1], vec![1], vec![2]],
            "glsp",
            "pairs-strict",
            "1/2",
            "3/4",
        );
        let (s, c) = validate(&q).unwrap();
        assert_eq!(
            glsp(&q, s, c, &mut Counters::default())[0].windows[0].count,
            2
        );
        q.count_mode = "tail-strict".into();
        assert!(glsp(&q, s, c, &mut Counters::default()).is_empty());
    }
    #[test]
    fn forward_windows_preserve_failure_reset_and_short_tail() {
        let s = Ratio::parse("1/2").unwrap();
        assert_eq!(forward_windows(&[0, 1, 4], 5, 2, s), vec![(0, 4)]);
        assert_eq!(forward_windows(&[2, 3], 4, 2, s), vec![(2, 3)]);
        assert!(forward_windows(&[0], 1, 2, s).is_empty());
    }
    #[test]
    fn reject_non_atomic_input_and_unknown_counting() {
        let q = query(vec![vec![1, 2]], "glsp", "pairs-strict", "1/2", "0");
        assert!(validate(&q).is_err());
        let q = query(vec![], "sspm", "pairs-strict", "1/2", "0");
        assert!(validate(&q).is_err());
    }
}
