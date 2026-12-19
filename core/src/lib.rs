//! Pure geometry. Coordinates and widths share a caller-defined unit.

/// Return the two endpoints of a horizontal span, or None for invalid geometry.
pub fn symmetric_span(center: f64, width: f64) -> Option<(f64, f64)> {
    if width < 0.0 || !width.is_finite() {
        return None;
    }
    let left = center - width / 2.0;
    let right = center + width / 2.0;
    (left.is_finite() && right.is_finite()).then_some((left, right))
}

#[test]
fn span_contract() {
    assert_eq!(symmetric_span(512.0, 201.5), Some((411.25, 612.75)));
    assert_eq!(symmetric_span(-1.0, 0.0), Some((-1.0, -1.0)));
    assert_eq!(symmetric_span(0.0, -1.0), None);
    assert_eq!(symmetric_span(f64::NAN, 2.0), None);
    assert_eq!(symmetric_span(f64::MAX, f64::MAX), None);
}
pub mod body;
pub mod head;
