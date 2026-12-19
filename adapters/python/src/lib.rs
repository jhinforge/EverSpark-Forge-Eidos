use pyo3::{exceptions::PyValueError, prelude::*};

#[pyfunction]
fn symmetric_span(center: f64, width: f64) -> PyResult<(f64, f64)> {
    eidos_core::symmetric_span(center, width)
        .ok_or_else(|| PyValueError::new_err("expected nonnegative width and finite endpoints"))
}

#[pymodule]
fn eidos_native(module: &Bound<'_, PyModule>) -> PyResult<()> {
    module.add_function(wrap_pyfunction!(symmetric_span, module)?)?;
    Ok(())
}
