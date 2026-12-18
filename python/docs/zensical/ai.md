# Develop with AI

PyPalmSens includes two official [agent skills](https://agentskills.io/specification), bundled with the Python package:

- `pypalmsens`: connecting, methods, callbacks, multichannel runs, and data analysis
- `pypalmsens-lablink`: Lablink Hub and RackMount 16CH

After [inststalling PyPalmSens](./installation.md), run [Library Skills](https://library-skills.io/use/) from your project directory, and follow the interactive prompt:

```bash
uvx library-skills
```

Your agent can then use the skill automatically when working on PyPalmSens code.

## Install without prompts

For agents and scripts, install the skills without interactive prompts:

```bash
uvx library-skills install --skill pypalmsens --yes
uvx library-skills install --skill pypalmsens-lablink --yes
```

For Claude Code, add `--claude` to install in `.claude/skills`:

```bash
uvx library-skills install --skill pypalmsens --yes --claude
uvx library-skills install --skill pypalmsens-lablink --yes --claude
```

Use `--copy` if your system does not support symlinks (e.g. Windows).

## Check your environment

The .NET runtime loads on import, and instruments need drivers and port permissions. Have your agent run the preflight before writing device code:

```bash
python .agents/skills/pypalmsens/scripts/preflight.py
```

It reports the Python version, whether the .NET runtime loads, the installed package and SDK versions, discoverable instruments, and whether `pandas` and `matplotlib` are present. It exits non-zero when `pypalmsens` cannot be imported.

On Linux, `ps.discover()` raises when the FTDI driver or device permissions are missing rather than returning an empty list. That is an environment problem, not "no instruments connected".

## Work without a device

Most of an app does not need hardware in the loop.

- Save and reload a `.psmethod` file to check method-generating code.
- Load a `.pssession` file with `ps.load_session_file()` to develop analysis. The
  [examples directory](https://github.com/palmsens/palmsens-sdk/tree/main/python/examples) has a demo session.
- Keep instrument calls in one module so the rest is plain functions.

The examples directory also holds runnable scripts for single and multichannel measurements, streaming, aborting on a threshold, MethodSCRIPT, multiplexers and Lablink.

## Before running a measurement

A measurement applies real potentials and currents to a cell. Put the boundaries in your prompt:

- the cell is safe for the requested parameters
- keep test runs short, with a deliberate current range
- use `with ps.connect(...) as manager:` and switch the cell off when controlling it manually
- an abort on a threshold must stop, not retry

## Verify the result

A reported measurement is unverified until you have read the file back. Ask your agent to save each run, then inspect it yourself:

```python
import pypalmsens as ps

measurement = ps.measure(method)
ps.save_measurement('run.pssession', measurement)

loaded = ps.load_measurement('run.pssession')
print(loaded.title, loaded.device.type, len(loaded.curves))
print(loaded.curves[0].y_array[:5])
```

`pandas` and `matplotlib` are not dependencies of PyPalmSens. Install them in your project environment if you need `to_dataframe()` or `plot()`.

## Lablink and RackMount

Lablink runs the measurement on the hub and stores the result there, so the run continues after you disconnect. It needs the extra:

```bash
pip install "pypalmsens[lablink]"
```

An instrument or channel must be claimed before use. The claim is released when the `async with` block exits, or when the measurement ends if you set `auto_release=True`.
A claim is a reservation, not a lock. Any user can release it from the dashboard, and every account has the same rights, including access to other users' stored measurements.

On a shared hub, put the boundaries in your prompt:

- claim only the instrument serials that belong to your project
- never force-claim an instrument someone else is using
- abort only jobs your client started

Fast CV, fast impedance, corrosion methods and the Impedance stage of MixedMode are unsupported, and EIS/GEIS lack time/potential scans, fixed frequency and MaxEqTime. Multiplexer, bipot, triggers, save-to-internal-storage and hardware sync are not yet
supported either. See [the status page](lablink/status.md). Live data and events come over SignalR, which needs a client library of its own.

## Read more

- [Installation](installation.md) for drivers and permissions
- [Methods](methods.md) and [Connecting and Measuring](measuring.md)
- [Working with Data](data.md) for analysis, peaks and circuit fitting
- [Lablink](lablink/index.md) for Lablink hub and RackMount
