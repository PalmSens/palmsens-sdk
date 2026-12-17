# Develop with AI

PyPalmSens includes official [agent skills](https://agentskills.io/specification), bundled with the Python
package, with guidance for the version installed in your project. Your agent loads them automatically when
it works on electrochemistry code, so it starts from correct API usage, platform requirements and safe
measurement defaults instead of guessing.

Two skills ship with the package:

- `pypalmsens` — discovering and connecting, building methods, callbacks, multichannel runs, files and data
  analysis, plus an environment preflight script.
- `pypalmsens-lablink` — Lablink Hub and RackMount 16CH: claims, hub-run measurements, stored data, events.

Parameter lists, peak detection options and circuit fitting stay in the docstrings and the documentation
pages; the skills cover the parts an agent gets wrong without them.

## Install the skills

After installing PyPalmSens, run [Library Skills](https://library-skills.io/) from your project directory:

```bash
uvx library-skills        # or: npx library-skills
```

Select the skills and `.agents/skills` for Codex and most agents, or `.claude/skills` for Claude Code. You
can select both. The installed skills are symlinks into your environment, so they always match the version
of PyPalmSens you have installed.

## Install without prompts

For agents and scripts, select the skills without interactive prompts:

```bash
uvx library-skills install --skill pypalmsens --yes
```

Add `--claude` to also install into `.claude/skills` for Claude Code:

```bash
uvx library-skills install --skill pypalmsens --yes --claude
```

Include the Lablink skill as well when you use a hub:

```bash
uvx library-skills install --all --yes
```

To see what is available, or to verify that the links still point at the packaged copies after an upgrade:

```bash
uvx library-skills scan --json
uvx library-skills --check
```

## Check your environment first

Electrochemistry code fails on the environment before it fails on the API: the .NET runtime loads when you
import `pypalmsens`, and instruments need drivers and serial-port permissions. Have your agent run the
bundled preflight before writing device code:

```bash
python .agents/skills/pypalmsens/scripts/preflight.py
```

It reports the Python version, whether the .NET runtime loads, the installed package and SDK versions, which
instruments are discoverable, and whether `pandas` and `matplotlib` are present. It prints hints for each
problem, and exits non-zero when the package cannot be imported, so it also works as a setup gate in CI.

!!! tip

    Ask for this explicitly at the start of a session: *"Run the pypalmsens preflight script and fix the
    environment problems before writing any code."*

## Develop without a device attached

You do not need hardware in the loop to build most of an app.

- Validate and serialize a method instead of measuring it. Saving and reloading a `.psmethod` file works with
  no instrument connected, which makes it a good check for code that generates methods.
- Develop analysis against a real `.pssession` file: `ps.load_session_file()` needs no device. If you do not
  have measurement data yet, use the demo session in the
  [examples directory](https://github.com/palmsens/palmsens-sdk/tree/main/python/examples).
- Keep instrument calls in one module and put conversion, analysis and reporting in plain functions, so the
  testable half of the app never touches hardware.

!!! note

    On Linux, `ps.discover()` raises when the FTDI driver or device permissions are missing rather than
    returning an empty list. Treat that as an environment problem, not as "no instruments connected".

## Keep hardware work safe

A measurement applies real potentials and currents to a real cell, so make the boundaries explicit in your
prompts:

- Confirm the instrument is connected and the cell is safe for the parameters before running a measurement.
- Keep test runs short — a few seconds of `run_time` and a deliberate current range.
- Always use `with ps.connect(...) as manager:` so a crash still releases the instrument, and switch the cell
  off when manually controlling it.
- Abort on a threshold must terminate, not retry in a loop.
- On a shared Lablink hub, confirm which channels are yours, never force-claim, and abort only jobs your own
  client started.

!!! tip

    A useful review prompt: *"Review this code for anything that could energize a cell unexpectedly or leave
    an instrument connected, using the pypalmsens skill."*

## Upgrade your code after updating PyPalmSens

After upgrading the package, let the skill review existing code against the installed version:

```text
Use the pypalmsens skill to review my code against the version I just installed.
Flag parameter names that changed, anything unsupported by my instrument, and patterns
with a better alternative. Then run the offline checks.
```

Review the changes yourself and run your tests. Check that the skill symlinks still resolve with
`uvx library-skills --check`.

## Start from an example

The [examples directory](https://github.com/palmsens/palmsens-sdk/tree/main/python/examples) holds runnable
scripts for single and multichannel measurements, streaming to CSV, aborting on a threshold, MethodSCRIPT,
multiplexers and Lablink. They are executed in CI, so they stay current with the library. Asking your agent
to adapt one is usually faster than generating a measurement script from scratch.

## Verify what your agent produced

Treat a reported measurement as unverified until there is a file to read. Save each run and inspect it:

```python
import pypalmsens as ps

measurement = ps.measure(method)
ps.save_measurement('run.pssession', measurement)

loaded = ps.load_measurement('run.pssession')
print(loaded.title, loaded.device.type)
print(loaded.curves[0].plot())      # needs matplotlib
```

If `pandas` or `matplotlib` is missing, install them in your project environment — neither is a dependency of
PyPalmSens.

## Read more

- [Installation](installation.md) for platform-specific drivers and permissions
- [Methods](methods.md) and [Connecting and Measuring](measuring.md) for measurement workflows
- [Working with Data](data.md) for analysis, peaks and circuit fitting
- [Lablink](lablink/index.md) for hub and RackMount control
- `help(ps.<name>)` gives the same detail as the documentation pages
