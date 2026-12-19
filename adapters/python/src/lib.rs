use pyo3::{exceptions::PyValueError, prelude::*};

#[pyfunction]
fn symmetric_span(center: f64, width: f64) -> PyResult<(f64, f64)> {
    eidos_core::symmetric_span(center, width)
        .ok_or_else(|| PyValueError::new_err("expected nonnegative width and finite endpoints"))
}

use eidos_core::body::{female, Points, Values};

#[pyfunction]
fn female_body(height: f64, heads: f64, factors: Values) -> PyResult<(Values, Points)> {
    female(height, heads, &factors).map_err(PyValueError::new_err)
}

#[pymodule]
fn eidos_native(module: &Bound<'_, PyModule>) -> PyResult<()> {
    module.add("REFERENCE_HEADS", eidos_core::body::HEADS)?;
    module.add_function(wrap_pyfunction!(female_body, module)?)?;
    module.add_function(wrap_pyfunction!(symmetric_span, module)?)?;
    Ok(())
}
