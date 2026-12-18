# Files and data

Analysis tutorials — peak-finder tuning, smoothing, baseline correction, circuit fitting — are at
<https://dev.palmsens.com/python/latest/_attachments/>; for signatures use `help(ps.data.Curve)` and
`help(ps.fitting.CircuitModel)`.

`pandas` and `matplotlib` are **not** dependencies of `pypalmsens`. Anything using `to_dataframe()` or
`plot()` needs them installed in the project environment.

## File functions

| Format | Functions |
|---|---|
| `.pssession` | `load_session_file(path)` → `list[Measurement]`; `load_measurement(path)` → one `Measurement`; `save_session_file(path, measurements)`; `save_measurement(path, measurement)` |
| `.psmethod` | `load_method_file(path)` → `MethodType`; `save_method_file(path, method)` — PSTrace-compatible, and usable as an offline round-trip |
| `.jsonl` stream | `load_stream_file(path)` → `Measurement` (JSON Lines; read-only — there is no save counterpart) |

- `load_measurement` raises when the session holds more than one measurement — use `load_session_file`
  and index instead. `load_session_file` raises `FileNotFoundError` for a missing path.
- `save_measurement` raises `TypeError` if you hand it a list; that is `save_session_file`'s job.

## Two views of a measurement

- `measurement.dataset` — the raw recording, like the PSTrace *Data* tab. It behaves like a mapping of named
  `DataArray`s: `dataset['Time']`, `dataset.arrays()`, `dataset.array_types`,
  `dataset.arrays(type='Current')`. `dataset.to_dataframe()` needs pandas.
- `measurement.curves` — the plotted data, a **list** of `Curve`. Each has `title`, `x_label`/`x_unit`,
  `y_label`/`y_unit`, `x_array`/`y_array`, `plot()`, `peaks`, `find_peaks()`, and — for CV/LSV only —
  `find_peaks_semiderivative()`.
- Impedance runs additionally carry `measurement.eis_data` (check whether it is a list before passing it
  to `ps.fitting.CircuitModel.fit()`).

Two `Curve` methods mutate, which matters when you re-analyse a loaded file: `curve.smooth(...)` and
`curve.savitsky_golay(...)` operate **in place**, and `curve.remove_baseline(...)` returns a
`BaselineResult` namedtuple as `(corrected, baseline)` without touching the original.

Metadata worth surfacing in an app: `measurement.title`, `timestamp`, `device.type`, `device.serial`,
`device.firmware`, `channel` (`-1` when not recorded on a channelized instrument), `method`.
`measurement.ocp_value` exists for OCP runs.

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
