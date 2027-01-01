//! Optional process-wide support-evaluation counter, including Rayon workers.
//!
//! Build with `window-metrics` for counting only; use a separate build without
//! this feature for timing. Reset/read only when no mining call is running.
#[cfg(feature = "window-metrics")]
use std::sync::atomic::{AtomicU64, Ordering};

#[cfg(feature = "window-metrics")]
static EVALUATIONS: AtomicU64 = AtomicU64::new(0);

/// Record one actual window-support calculation (not a skipped start).
#[inline]
pub fn record_window_evaluation() {
    #[cfg(feature = "window-metrics")]
    EVALUATIONS.fetch_add(1, Ordering::Relaxed);
}

/// Reset the counter in a process dedicated to a single measurement.
pub fn reset() {
    #[cfg(feature = "window-metrics")]
    EVALUATIONS.store(0, Ordering::Relaxed);
}

/// Return None when instrumentation was compiled out.
pub fn window_evaluations() -> Option<u64> {
    #[cfg(feature = "window-metrics")]
    return Some(EVALUATIONS.load(Ordering::Relaxed));
    #[cfg(not(feature = "window-metrics"))]
    None
}
