//! Conversion from thesis closed-window spans to the existing bin-count API.

/// Convert [s_j, s_j+W_j] to B_j=W_j+1 bins without silently changing legacy APIs.
pub fn bins_from_spans(spans: &[usize]) -> Result<Vec<usize>, &'static str> {
    if spans.is_empty() || spans[0] == 0 {
        return Err("time span must be >= 1; spatial spans may be zero");
    }
    spans
        .iter()
        .map(|w| w.checked_add(1).ok_or("window span overflow"))
        .collect()
}

