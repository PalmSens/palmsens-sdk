# Files and data

Analysis tutorials, peak-finder tuning, smoothing, baseline correction and circuit fitting are documented at
<https://dev.palmsens.com/python/latest/>; use `help(ps.data.Curve)` and `help(ps.fitting.CircuitModel)`.

`pandas` and `matplotlib` are **not** dependencies of `pypalmsens`. If the code needs `to_dataframe()` or
`plot()`, they must be installed in the project environment.

## File functions

| Format | Functions |
|---|---|
| `.pssession` | `load_session_file(path)` → `list[Measurement]`, `load_measurement(path)` → one measurement, `save_session_file(path, measurements)`, `save_measurement(path, measurement)` |
| `.psmethod` | `load_method_file(path)`, `save_method_file(path, method)` — PSTrace-compatible, and usable as an offline round-trip |
| streamed data | `load_stream_file(path)` |

`load_measurement` raises `ValueError` when the file holds more than one measurement.

## Two views of a measurement

- `measurement.dataset` — the raw recording, like the PSTrace Data tab. It behaves like a mapping of named
  `DataArray`s, and `dataset.to_dataframe()` gives a pandas frame.
- `measurement.curves` — plotted data, with `curve.x_array` / `curve.y_array`, `curve.plot()`,
  `curve.peaks`, `curve.find_peaks()`. Impedance runs additionally expose `measurement.eis_data`, which is
  what `ps.fitting.CircuitModel.fit()` takes.

Metadata worth surfacing in an app: `measurement.title`, `timestamp`, `device.type`, `device.serial`,
`channel`, `method`, `ocp_value`.

## Offline dry run

No device needed, and a good regression target for code that generates methods:

```python
import tempfile, pathlib
import pypalmsens as ps

method = ps.CyclicVoltammetry(scanrate=0.1, vertex1_potential=-0.5, vertex2_potential=1.0)
with tempfile.TemporaryDirectory() as tmp:
    path = pathlib.Path(tmp) / 'check.psmethod'
    ps.save_method_file(path, method)
    assert ps.load_method_file(path) == method
```

Loading a `.pssession` file also needs no device, which is how analysis code gets developed without
hardware. If the user has no data file, point them at the demo session in the
[examples directory](https://github.com/palmsens/palmsens-sdk/tree/main/python/examples).
