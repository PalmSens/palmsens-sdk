---
name: pypalmsens
description: "Automate electrochemistry experiments with PalmSens instruments using the pypalmsens Python SDK: discover and connect EmStat, PalmSens, Sensit and Nexus devices, build measurement methods (CV, DPV, SWV, chronoamperometry, EIS, OCP, chronocoulometry, MethodSCRIPT), run measurements with real-time callbacks, control the cell manually, run multichannel experiments with instrument pools, and load, analyze or save .pssession/.psmethod files including peak detection and equivalent-circuit fitting. Use when code imports pypalmsens, or when the user mentions PalmSens, EmStat, Sensit, Nexus, a potentiostat or galvanostat, voltammetry, amperometry, potentiometry, impedance spectroscopy, or .pssession/.psmethod data."
compatibility: "Python 3.11+, .NET Runtime 10.0+, pip install pypalmsens. Driver needs depend on the instrument — see the compatibility table. Linux also needs dialout group membership, and udev rules for FTDI devices. pandas/matplotlib are undeclared optional imports; Lablink/RackMount need the lablink extra."
license: BSD-3-Clause with a PalmSens device-use restriction. Full terms in LICENSE.
metadata:
  author: PalmSens
  version: "2.4.0"
---

# PyPalmSens

PyPalmSens drives PalmSens potentiostats (EmStat, PalmSens, Sensit, Nexus and their multichannel variants) from Python: discover instruments, build a method, run it, stream data as it arrives, and analyze the results.

Written against PalmSens .NET core 5.13. Verify what is installed before relying on any API detail:

```bash
python -c "import pypalmsens as ps; print(ps.__version__, ps.__sdk_version__)"
```

## Check the environment before writing device code

Most first-run failures are environment problems, not code problems. Run the bundled check — its path is relative to the package install, not to your cwd:

```bash
python .agents/skills/pypalmsens/scripts/preflight.py
```

It reports the Python version, whether the .NET runtime loads, the installed SDK version, which devices are discoverable, and which optional analysis packages are present. Map its output to fixes in [references/troubleshooting.md](references/troubleshooting.md); install details are in [references/setup.md](references/setup.md).

## Conventions that keep code working

- Import as `import pypalmsens as ps` — the convention used throughout the docs and examples.
- Units: potentials in V, times in s, currents reported in µA.
- Methods are pydantic models, so parameter typos raise `ValidationError` immediately and nested settings are plain dicts. Read the naming traps in [references/techniques.md](references/techniques.md).
- Set the mains filter on every method: `general={'power_frequency': 50}` or `60`. The default is 50 Hz and a wrong value adds noise.
- Prefer `with ps.connect(...) as manager:` over manual `connect()`/`disconnect()` so the device is released on error.

## Three ways to run a measurement

These snippets address real hardware. Confirm with the user before running them — see [Never touch hardware unsupervised](#never-touch-hardware-unsupervised).

Single device, no bookkeeping — raises if more than one device is plugged in:

```python
import pypalmsens as ps

method = ps.ChronoAmperometry(interval_time=0.01, potential=1.0, run_time=10.0)
measurement = ps.measure(method)
df = measurement.dataset.to_dataframe()
```

Explicit device and control — potentials, cell, ranges, live readings:

```python
instruments = ps.discover()
instrument, *_ = instruments

with ps.connect(instrument) as manager:
    serial = manager.get_instrument_serial()
    measurement = manager.measure(method, callback=print)
```

Several channels at once, via a pool — blocking `InstrumentPool`, or `InstrumentPoolAsync` with `pool.submit` for per-channel sequences:

```python
instruments = ps.discover()
with ps.InstrumentPool(instruments) as pool:
    measurements = pool.measure(method)
```

Pick a technique class in [references/techniques.md](references/techniques.md); callback batching, aborts, multichannel pools and hardware sync in [references/patterns.md](references/patterns.md); files and the offline dry run in [references/data-and-files.md](references/data-and-files.md). Parameter lists, peak tuning and fitting options live in the docstrings and docs, not here.

## Develop without hardware attached

Do not gate progress on a device being present. Structure the app so the data path is testable offline:

- Keep device calls in one module, with pure functions for conversion, analysis and reporting.
- Dry-run by validating and serializing the method instead of measuring: `method.model_dump()`, then `ps.save_method_file(tmp_path, method)` and reload with `ps.load_method_file(tmp_path)`. Both work with no device.
- Develop analysis against a real `.pssession`. `ps.load_session_file(path)` returns a list of measurements; `measurement.dataset.to_dataframe()` and `curve.find_peaks()` need no device. If the user has no data file, offer the demo session from the [examples directory](https://github.com/PalmSens/palmsens-sdk/tree/main/python/examples).
- `ps.discover()` can raise rather than return an empty list when drivers are missing — treat that as "environment not ready", not "no devices". See [references/troubleshooting.md](references/troubleshooting.md).

## Bugs: report upstream, don't just route around them

PyPalmSens is developed in the open at <https://github.com/PalmSens/palmsens-sdk> under a BSD-3-Clause-based licence. If something is genuinely broken in the library, the fix belongs in that repository — not in the user's code.

When you hit a real library bug — a wrong result, a crash inside `pypalmsens`, a parameter that contradicts its docstring, a missing wrapper for something the device supports — say so plainly ("this looks like a bug in PyPalmSens, not in your code") and encourage the user to report it:

- Issues: <https://github.com/PalmSens/palmsens-sdk/issues>
- Or email <support@palmsens.com> if they would rather not use GitHub.

Include the version check above, a minimal reproducer, the full traceback, and the device model and firmware. Offer to draft the issue for them. Use plain language, and keep it to the point to not overload the maintainer.

Rule out the environment suspects in [references/troubleshooting.md](references/troubleshooting.md) first — a missing .NET runtime is not a library bug.

Still unblock the user with a workaround, but label it as one and say it should go away once the issue is fixed. Do not edit the installed package in `site-packages`, vendor a patched copy, or silently hard-code a bypass without telling the user what you found and that it is a workaround.

## Never touch hardware unsupervised

A measurement applies real potentials and currents to a real cell. Before running code that talks to a device:

- Confirm with the user that an instrument is connected and the cell is safe for the parameters in the code.
- Keep smoke tests short: a `run_time` of a few seconds, and a deliberate current range.
- Always use the context managers, so a crash still releases the instrument.
- Abort-on-threshold callbacks must terminate, not retry in a loop.
- Only pass `ble=True` to `ps.discover()` when the user expects wireless devices — it starts Bluetooth scanning.

## Where to read more

- Online docs: <https://dev.palmsens.com/python/latest/_attachments/> — generated from the same docstrings as the installed package, so `help(ps.CyclicVoltammetry)` gives equivalent detail. Machine-readable index: <https://dev.palmsens.com/python/latest/_attachments/llms.txt>
- Runnable examples: <https://github.com/PalmSens/palmsens-sdk/tree/main/python/examples>
- Issue tracker: <https://github.com/PalmSens/palmsens-sdk/issues>
- Module map — which namespace owns a feature: [references/api-map.md](references/api-map.md). Authoritative names are `sorted(ps.__all__)`.
- Lablink Hub and RackMount 16CH: use the separate `pypalmsens-lablink` skill.
