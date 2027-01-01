//! Exact ablations for reproducible batch experiments.
//!
//! `experiment-metrics` enables counters and the ordinary miner's counters.
//! Use a separate build without that feature for runtime measurements.

use std::collections::BTreeMap;

use serde::{Deserialize, Serialize};

use crate::lagged::{DenseRangePair, Error, RangeParameters};

/// Directed-search mechanisms retained by an ablation.
#[derive(Debug, Clone, Copy, Default, PartialEq, Eq, Serialize, Deserialize)]
#[serde(rename_all = "kebab-case")]
pub enum Variant {
    /// Ordinary left restrictions, directed-parent intersection and stride skipping.
    #[default]
    Full,
    /// Ordinary left restrictions only; directed parents must still exist.
    LeftOnly,
    /// Directed-parent interval intersection, without an ordinary prepass.
    ParentOnly,
    /// Parent existence checks, without either interval restriction.
    NoInterval,
    /// Full restrictions, evaluating every allowed window start individually.
    StartScan,
    /// No interval restrictions or ordinary prepass; evaluate every start.
    NoIntervalNoSkip,
}

impl Variant {
    pub(crate) fn left_pruning(self) -> bool {
        matches!(self, Self::Full | Self::LeftOnly | Self::StartScan)
    }

    pub(crate) fn parent_pruning(self) -> bool {
        matches!(self, Self::Full | Self::ParentOnly | Self::StartScan)
    }

    pub(crate) fn unit_scan(self) -> bool {
        matches!(self, Self::StartScan | Self::NoIntervalNoSkip)
    }
}

/// Ordinary Apriori-Window implementation used by the left prepass.
#[derive(Debug, Clone, Copy, Default, PartialEq, Eq, Serialize, Deserialize)]
#[serde(rename_all = "kebab-case")]
pub enum OrdinaryVariant {
    /// Scan Stride Skipping and Apriori Interval Pruning.
    #[default]
    Full,
    /// Neither ordinary optimization.
    Naive,
    /// Scan Stride Skipping only.
    StrideOnly,
    /// Apriori Interval Pruning only.
    PruningOnly,
}

/// Experimental options; defaults preserve the public miner's behavior.
#[derive(Debug, Clone, Copy, Default, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct MiningOptions {
    /// Directed-search variant.
    pub variant: Variant,
    /// Ordinary prepass variant, ignored when left pruning is disabled.
    pub ordinary_variant: OrdinaryVariant,
}

/// Allocation-free mechanism counters, enabled only in the metrics build.
#[derive(Debug, Default, Serialize)]
pub struct Counters {
    /// Antecedent posting entries visited by earliest matching.
    pub antecedents_visited: u64,
    /// Initial singleton by singleton candidate pairs.
    pub base_pairs: u64,
    /// Cached simultaneous itemset posting lookups.
    pub cache_hits: u64,
    /// Simultaneous itemset postings constructed by intersection.
    pub cache_misses: u64,
    /// Allowed start components over evaluated candidates.
    pub candidate_components: u64,
    /// Allowed integer window starts over evaluated candidates.
    pub candidate_starts: u64,
    /// Legacy endpoint-sweep counter; zero for the antecedent stride implementation.
    pub clipped_pieces: u64,
    /// Consequent pointer advances during earliest matching.
    pub consequent_advances: u64,
    /// Legacy endpoint-sweep counter; zero for the antecedent stride implementation.
    pub distinct_endpoints: u64,
    /// Candidates sent to exact matching.
    pub evaluated: u64,
    /// Unique per-level candidates submitted to parent/range checks.
    pub generated: u64,
    /// Sum of antecedent posting lengths over evaluated candidates.
    pub left_posting_lengths: u64,
    /// Dense start components retained by the ordinary prepass.
    pub ordinary_components: u64,
    /// Sum of dense integer starts in the ordinary prepass output.
    pub ordinary_dense_starts: u64,
    /// Ordinary dense itemsets retained by the prepass.
    pub ordinary_patterns: u64,
    /// Dense start components in the final directed output.
    pub output_components: u64,
    /// Directed patterns in the final output.
    pub output_patterns: u64,
    /// Candidates rejected because their allowed starts are empty.
    pub rejected_empty_range: u64,
    /// Candidates with no ordinary dense left itemset.
    pub rejected_left: u64,
    /// Left extension attempts rejected before deduplication.
    pub rejected_left_extensions: u64,
    /// Candidates rejected because an immediate parent is absent.
    pub rejected_missing_parent: u64,
    /// Evaluated candidates with no dense start component.
    pub rejected_non_dense: u64,
    /// Sum of consequent posting lengths over evaluated candidates.
    pub right_posting_lengths: u64,
    /// Individual window starts evaluated by Start-scan.
    pub start_evaluations: u64,
    /// Window supports actually evaluated by lag-stage Scan Stride Skipping.
    pub stride_evaluations: u64,
    /// Allowed starts whose individual support evaluation was skipped.
    pub stride_skipped_starts: u64,
    /// Qualifying antecedents in the lag posting list before window evaluation.
    pub valid_contributions: u64,
}

/// Mechanism counts, collected only in an instrumented build.
#[derive(Debug, Default, Serialize)]
pub struct Metrics {
    /// Exact ordinary prepass output, written separately by the worker.
    #[serde(skip)]
    pub ordinary_output: Vec<crate::lagged::DenseItemset>,
    /// Fixed integer counters; updates allocate no strings or map entries.
    pub counters: Counters,
    /// Unique candidates submitted to parent/range checks, by total size.
    pub generated_by_size: BTreeMap<usize, u64>,
    /// Candidates sent to exact matching, by total size.
    pub evaluated_by_size: BTreeMap<usize, u64>,
}

/// Exact output and the ordinary-prepass portion of the mining time.
#[derive(Debug, Default)]
pub struct MiningRun {
    /// Sorted complete output, including dense starts and original coverage.
    pub patterns: Vec<DenseRangePair>,
    /// Seconds spent constructing and retaining the ordinary left index.
    pub prepass_seconds: f64,
    /// Present only when compiled with `experiment-metrics`.
    pub metrics: Option<Metrics>,
}

/// Run the same exact miner with selected mechanisms disabled.
///
/// All variants retain distinct antecedent counting, simultaneous itemsets,
/// parent existence checks, and antecedent-only observation windows.
///
/// # Errors
/// Returns [`Error`] for invalid parameters or coordinate overflow.
pub fn mine_with_options(
    baskets: &[Vec<i64>],
    params: &RangeParameters,
    options: MiningOptions,
) -> Result<MiningRun, Error> {
    crate::lagged::range::mine_configured(baskets, params, options)
}
