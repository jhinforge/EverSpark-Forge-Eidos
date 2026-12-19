//! Experimental silhouette controls. Neither input changes the head height.
use crate::body::Values;

/// A zero style amount with adaptation off reproduces the original outline.
/// The coefficients are artistic choices, not anthropometric measurements.
pub fn profile(head: f64, shoulder: f64, adaptive: bool, youth: f64) -> Result<Values, String> {
    if ![head, shoulder].iter().all(|v| v.is_finite() && *v > 0.) || !youth.is_finite() {
        return Err("invalid head profile".into());
    }
    let style = (youth / 100.).tanh();
    let base = head * 153.8 / 228.9;
    // Close to the reference, width follows sqrt(head height * shoulder width).
    // Ease the correction at extreme ratios to avoid an excessively narrow face.
    let mismatch = ((head / shoulder) / (228.9 / 407.8_f64)).ln().max(0.);
    let correction = if adaptive {
        (mismatch / 0.30).tanh()
    } else {
        0.
    };
    let width = base * (1. - 0.15 * correction) * (1. + 0.045 * style);
    if !width.is_finite() || width <= 0. {
        return Err("invalid head width".into());
    }
    Ok(Values::from([
        ("width_mm".into(), width),
        ("widest_y".into(), 0.45 + 0.025 * correction + 0.095 * style),
        ("crown".into(), 2. / 3. - 0.09 * correction - 0.07 * style),
        ("cheek".into(), 0.50 - 0.045 * correction - 0.07 * style),
        ("jaw".into(), 0.45 + 0.035 * correction + 0.07 * style),
        ("neck".into(), 0.52 - 0.045 * correction - 0.045 * style),
        ("shoulder_lift".into(), 0.30 * style),
    ]))
}

#[test]
fn stable_reference_and_independent_controls() {
    let original = profile(320., 407.8, false, 0.).unwrap();
    let narrow = profile(320., 407.8, true, 0.).unwrap();
    let broad = profile(320., 500., true, 0.).unwrap();
    assert_eq!(original["width_mm"], 320. * 153.8 / 228.9);
    assert!(narrow["width_mm"] < broad["width_mm"] && broad["width_mm"] < original["width_mm"]);
    let rounded = profile(320., 407.8, false, 100.).unwrap();
    assert!(rounded["widest_y"] > original["widest_y"]);
    assert!(rounded["jaw"] > original["jaw"]);
    assert!(profile(320., 407.8, false, f64::NAN).is_err());
}
