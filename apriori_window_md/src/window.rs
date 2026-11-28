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

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn closed_spans_include_both_endpoints() {
        assert_eq!(bins_from_spans(&[2, 0, 3]), Ok(vec![3, 1, 4]));
        assert!(bins_from_spans(&[]).is_err());
        assert!(bins_from_spans(&[0]).is_err());
        assert!(bins_from_spans(&[usize::MAX]).is_err());
    }
}
