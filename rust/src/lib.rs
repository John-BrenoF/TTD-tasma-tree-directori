mod walker;

use pyo3::prelude::*;

#[pyfunction]
fn scan_tree(path: &str, ignore_residuais: bool) -> PyResult<Vec<(String, usize, bool)>> {
    walker::scan_tree(path, ignore_residuais)
}

#[pymodule]
fn ttd_core(module: &Bound<'_, PyModule>) -> PyResult<()> {
    module.add_function(wrap_pyfunction!(scan_tree, module)?)
}
