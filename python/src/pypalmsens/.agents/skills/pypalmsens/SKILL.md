---
name: pypalmsens
description: Automate electrochemistry experiments with PalmSens instruments using the pypalmsens Python SDK - discover and connect EmStat, PalmSens, Sensit and Nexus devices, build measurement methods (cyclic voltammetry, DPV, SWV, chronoamperometry, EIS, OCP, chronocoulometry, MethodSCRIPT), run measurements with real-time callbacks, control the cell manually, run multichannel experiments with instrument pools, and load, analyze or save .pssession and .psmethod files including peak detection and equivalent-circuit fitting. Use when code imports pypalmsens, or when the user mentions PalmSens, EmStat, Sensit, Nexus, a potentiostat or galvanostat, voltammetry, amperometry, potentiometry, impedance spectroscopy, or .pssession/.psmethod data.
compatibility: "Python 3.11+ and a .NET Runtime 10.0+ on the machine (pip install pypalmsens). USB instruments need vendor drivers on Windows and, on Linux/macOS, the FTDI D2XX library plus serial-port permissions. pandas and matplotlib are optional analysis extras the package does not declare. Lablink and RackMount need the lablink extra."
license: BSD-3-Clause with a PalmSens device-use restriction. Full terms in LICENSE.
metadata:
  author: PalmSens
  version: "2.4.0"
---

# PyPalmSens

PyPalmSens drives PalmSens potentiostats (EmStat, PalmSens, Sensit, Nexus and their multichannel variants) from Python: discover instruments, build a method, run it, stream data as it arrives, and analyze the saved results.

Written against PalmSens .NET core 5.13. Verify what is installed before relying on any API detail:

```bash
python -c "import pypalmsens as ps; print(ps.__version__, ps.__sdk_version__)"
```

## Check the environment before writing device code

Most first-run failures are environment problems, not code problems. Run the bundled check from this skill's directory:

```bash
python scripts/preflight.py
```

It reports the Python version, whether the .NET runtime loads, the installed SDK version, which devices are discoverable, and which optional analysis packages are present. Map the output to fixes in [references/troubleshooting.md](references/troubleshooting.md); install details are in [references/setup.md](references/setup.md).

## Conventions that keep code working

- Import as `import pypalmsens as ps` — the convention used throughout the docs and examples.
- Units: potentials in V, times in s, currents reported in µA.
- Methods are pydantic models, so parameter typos raise `ValidationError` immediately and nested settings are plain dicts. Read the naming traps in [references/techniques.md](references/techniques.md).
- Set the mains filter on every method: `general={'power_frequency': 50}` or `60`. The default is 50 Hz and a wrong value adds noise.
- Prefer `with ps.connect(...) as manager:` over manual `connect()`/`disconnect()` so the device is released on error.

## Three ways to run a measurement

Single device, no bookkeeping:

```python
import pypalmsens as ps

method = ps.ChronoAmperometry(interval_time=0.01, potential=1.0, run_time=10.0)
measurement = ps.measure(method)  # raises if more than one device is plugged in
```

Explicit device and control (potentials, cell, ranges, live readings):

```python
instruments = ps.discover()
instrument, *_ = instruments

with ps.connect(instrument) as manager:
    serial = manager.get_instrument_serial()
    measurement = manager.measure(method, callback=print)
```

Several channels at once, via a pool (blocking `InstrumentPool`, or `InstrumentPoolAsync` with `pool.submit` for per-channel sequences):

```python
with ps.InstrumentPool(ps.discover()) as pool:
    measurements = pool.measure(method)
```

Choose a technique class in [references/techniques.md](references/techniques.md); callback batching, aborts, multichannel pools and hardware sync in [references/patterns.md](references/patterns.md); files and the offline dry run in [references/data-and-files.md](references/data-and-files.md). Everything else — parameter lists, peak tuning, fitting options — is in the docstrings and docs rather than repeated here.

## Develop without hardware attached

Do not gate progress on a device being present. Structure the app so the data path is testable offline:

- Keep device calls in one module, and pure functions for conversion, analysis and reporting.
- Dry-run by validating and serializing the method instead of measuring: `method.model_dump()`, then `ps.save_method_file(tmp_path, method)` and reload it with `ps.load_method_file(tmp_path)`. Both work with no device.
- Develop analysis against a real `.pssession` file. `ps.load_session_file(path)` returns a list of measurements; `measurement.dataset.to_dataframe()` and `curve.find_peaks()` need no device. If the user has no data file, offer the demo session from the [examples directory](https://github.com/palmsens/palmsens-sdk/tree/main/python/examples).
- Note that `ps.discover()` can raise rather than return an empty list when drivers are missing — treat that as "environment not ready", not "no devices". See [references/troubleshooting.md](references/troubleshooting.md).

## Never touch hardware unsupervised

A measurement applies real potentials and currents to a real cell. Before running code that talks to a device:

- Confirm with the user that an instrument is connected and the cell is safe for the parameters in the code.
- Keep smoke tests short: `run_time` of a few seconds, and a deliberate current range.
- Always use the context managers, so a crash still releases the instrument.
- Abort-on-threshold callbacks must terminate, not retry in a loop.
- `ps.discover(bluetooth=True)` starts Bluetooth scanning; only enable it when the user expects wireless devices.

## Where to read more

- Online docs: <https://dev.palmsens.com/python/latest/> — pages are generated from the same docstrings as the installed package, so `help(ps.CyclicVoltammetry)` gives the equivalent detail.
- Runnable examples: <https://github.com/palmsens/palmsens-sdk/tree/main/python/examples>
- Module map, so you know which namespace owns a feature: [references/api-map.md](references/api-map.md). Authoritative names are `sorted(ps.__all__)`.
- Lablink Hub and RackMount 16CH: use the separate `pypalmsens-lablink` skill.
