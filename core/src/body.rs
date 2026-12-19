//! AIST 1991–92, young women, mean measurements in mm. See README for IDs.
//! Internal units are independent of the viewport. Positive y goes down.
use std::collections::BTreeMap;

pub const HEIGHT: f64 = 1595.4;
pub const HEADS: f64 = HEIGHT / 228.9;
pub type Values = BTreeMap<String, f64>;
pub type Points = BTreeMap<String, (f64, f64)>;

const NECK: f64 = HEIGHT - 1277.7 - 228.9;
const ANKLE: f64 = 814.5 - 397.4 - 360.3;
const TORSO: f64 = 1277.7 - 814.5;

const REFERENCE: &[(&str, f64)] = &[
    ("thigh", 397.4),
    ("shin", 360.3),
    ("upper_arm", 288.7),
    ("forearm", 228.6),
    ("shoulder_width", 407.8),
    ("waist_width", 233.5),
    ("hip_width", 330.7),
    ("waist_girth", 657.9),
    ("hip_girth", 898.4),
];

/// Resolve independent millimetre inputs without rescaling unchanged segments.
/// Frame length combines the chin-to-shoulder and ankle-to-floor gaps.
pub fn independent(mm: &Values) -> Result<(f64, f64, Values), String> {
    let read = |key: &str| {
        mm.get(key)
            .copied()
            .filter(|n| n.is_finite() && *n > 0.)
            .ok_or_else(|| format!("missing or invalid length: {key}"))
    };
    let head = read("head_height")?;
    let frame = read("frame")?;
    let height = head + frame + read("torso")? + read("thigh")? + read("shin")?;
    let scale = height / HEIGHT;
    let mut factors = Values::new();
    for &(key, base) in REFERENCE {
        factors.insert(key.into(), read(key)? / (base * scale));
    }
    factors.insert("frame".into(), frame / ((NECK + ANKLE) * scale));
    Ok((height, height / head, factors))
}

/// Convert resolved measurements back to editable scale factors.
pub fn coefficients(m: &Values) -> Values {
    let scale = m["height"] / HEIGHT;
    let mut result = Values::new();
    for &(key, base) in REFERENCE {
        result.insert(key.into(), m[key] / (base * scale));
    }
    result.insert("frame".into(), m["frame"] / ((NECK + ANKLE) * scale));
    result.insert("torso".into(), m["torso"] / (TORSO * scale));
    result
}

pub fn female(height: f64, heads: f64, factors: &Values) -> Result<(Values, Points), String> {
    let positive = |x: f64| x.is_finite() && x > 0.;
    if !positive(height) || !positive(heads) {
        return Err("height and heads must be finite and positive".into());
    }
    let scale = height / HEIGHT;
    let mut m = Values::new();
    for &(key, value) in REFERENCE {
        m.insert(key.into(), value * scale);
    }
    for (key, &k) in factors {
        if !positive(k) {
            return Err(format!("invalid multiplier: {key}"));
        }
        if key == "torso" || key == "frame" {
            continue;
        }
        *m.get_mut(key)
            .ok_or_else(|| format!("unknown multiplier: {key}"))? *= k;
    }
    let head = height / heads;
    let frame_scale = scale * factors.get("frame").copied().unwrap_or(1.);
    m.insert("frame".into(), (NECK + ANKLE) * frame_scale);
    let shoulder = head + NECK * frame_scale;
    let ankle = height - ANKLE * frame_scale;
    // An explicit torso edit keeps the current thigh:shin ratio.
    // Without it, preserve the original leg-driven layout.
    if let Some(torso) = factors.get("torso") {
        let remaining = ankle - shoulder - TORSO * scale * torso;
        if remaining <= 0. {
            return Err("incompatible torso length".into());
        }
        let ratio = remaining / (m["thigh"] + m["shin"]);
        for key in ["thigh", "shin"] {
            m.insert(key.into(), m[key] * ratio);
        }
    }
    let knee = ankle - m["shin"];
    let hip = knee - m["thigh"];
    m.insert("torso".into(), hip - shoulder);
    let crotch = hip + (814.5 - 714.5) * frame_scale;
    let waist = shoulder + (hip - shoulder) * ((1277.7 - 957.9) / (1277.7 - 814.5));
    let arm = m["shoulder_width"] / 2. - 42. * frame_scale;
    let spread = (m["hip_width"].max(m["waist_width"]) / 2. + 45. * frame_scale - arm).max(0.);
    if arm <= 0. || spread >= m["upper_arm"] {
        return Err("incompatible arm span".into());
    }
    let elbow = shoulder + m["upper_arm"] * (1. - (spread / m["upper_arm"]).powi(2)).sqrt();
    let wrist = elbow + m["forearm"];
    let levels = [0., head, shoulder, waist, hip, crotch, knee, ankle, height];
    if !levels.windows(2).all(|a| a[0] < a[1])
        || !(shoulder < elbow && elbow < wrist && wrist < height)
    {
        return Err("incompatible head or limb lengths for this standing pose".into());
    }
    m.insert("height".into(), height);
    m.insert("head_height".into(), head);
    m.insert("head_width".into(), head * 153.8 / 228.9);
    m.insert("crotch_height".into(), height - crotch);
    if !m.values().all(|&x| positive(x)) {
        return Err("measurement out of range".into());
    }
    let mut p = Points::from([
        ("top".into(), (0., 0.)),
        ("chin".into(), (0., head)),
        ("crotch".into(), (0., crotch)),
    ]);
    // Stylized drawing anchors, not additional survey measurements.
    let axis = m["hip_width"] / 4.;
    for (name, x, y) in [
        ("head", m["head_width"] / 2., head * 0.45),
        ("shoulder", m["shoulder_width"] / 2., shoulder),
        ("waist", m["waist_width"] / 2., waist),
        ("hip", axis * 2., hip),
        ("arm", arm, shoulder),
        ("elbow", arm + spread, elbow),
        ("wrist", arm + spread, wrist),
        ("leg", axis, hip),
        ("knee", axis, knee),
        ("ankle", axis, ankle),
        ("sole", axis, height),
    ] {
        p.insert(format!("{name}_l"), (-x, y));
        p.insert(format!("{name}_r"), (x, y));
    }
    Ok((m, p))
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn reference_and_scaling() {
        let (m, p) = female(HEIGHT, HEADS, &Values::new()).unwrap();
        assert_eq!(m["waist_girth"], 657.9);
        for (key, y) in [("waist_r", 957.9), ("hip_l", 814.5), ("crotch", 714.5)] {
            assert!((HEIGHT - p[key].1 - y).abs() < 1e-8);
        }
        let (_, q) = female(2. * HEIGHT, HEADS, &Values::new()).unwrap();
        for (k, (x, y)) in p {
            assert_eq!(q[&k], (2. * x, 2. * y));
        }
    }
    #[test]
    fn controls() {
        let factors = Values::from([("shin".into(), 1.1)]);
        let (m, p) = female(HEIGHT, 7.5, &factors).unwrap();
        assert!((p["ankle_r"].1 - p["knee_r"].1 - 396.33).abs() < 1e-8);
        assert_eq!(p["sole_r"].1, HEIGHT);
        assert_eq!(p["chin"].1, HEIGHT / 7.5);
        assert_eq!(p["waist_r"].0 - p["waist_l"].0, m["waist_width"]);
        assert!(female(HEIGHT, 2., &factors).is_err());
        assert!(female(HEIGHT, f64::NAN, &factors).is_err());
        assert!(female(HEIGHT, HEADS, &Values::from([("typo".into(), 1.)])).is_err());
    }
}

#[test]
fn torso_modes() {
    let (m, p) = female(HEIGHT, HEADS, &Values::from([("torso".into(), 1.1)])).unwrap();
    assert!((m["torso"] - 509.52).abs() < 1e-8);
    assert!((m["thigh"] / m["shin"] - 397.4 / 360.3).abs() < 1e-8);
    assert_eq!(p["sole_r"].1, HEIGHT);
    let mut free = m.clone();
    *free.get_mut("torso").unwrap() += 50.;
    let (h, n, factors) = independent(&free).unwrap();
    let (adjusted, points) = female(h, n, &factors).unwrap();
    assert!((h - HEIGHT - 50.).abs() < 1e-8);
    for k in ["thigh", "shin", "head_height", "waist_width", "upper_arm"] {
        assert!((m[k] - adjusted[k]).abs() < 1e-8);
    }
    assert!((points["hip_r"].1 - p["hip_r"].1 - 50.).abs() < 1e-8);
    assert!(female(HEIGHT, HEADS, &Values::from([("torso".into(), 5.)])).is_err());
}
