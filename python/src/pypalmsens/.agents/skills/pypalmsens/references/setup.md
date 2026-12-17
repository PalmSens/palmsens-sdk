# Preconditions

Platform setup, per-instrument drivers, minimum firmware and the udev/FTDI details are documented at
<https://dev.palmsens.com/python/latest/_attachments/installation.html>. What follows is only what to verify
before writing device code.

- **Python 3.11+**, `pip install pypalmsens`.
- **.NET Runtime 10.0+.** PyPalmSens wraps the PalmSens .NET libraries and loads them *at import time*, so a
  missing runtime fails before any device code runs.
- **Optional deps you must add yourself:** `pandas` (`to_dataframe()`), `matplotlib` (`plot()`), and the
  `lablink` extra for hub work. None are declared dependencies.
- **Linux:** the user must be in the `dialout` group (then log out and back in), and FTDI-based instruments
  need the D2XX library installed.
- **Windows:** instruments need vendor drivers — already present if PSTrace/MultiTrace is installed.
- **Bluetooth devices are not scanned** unless `ps.discover(bluetooth=True)`.

## Verify

```bash
python -c "import pypalmsens as ps; print(ps.__version__, ps.__sdk_version__)"   # runtime loads
python -c "import pypalmsens as ps; print(ps.discover())"                        # devices visible
```

`scripts/preflight.py` runs these plus the group/driver/optional-dep checks and prints remediation hints.
On Linux `discover()` can raise `D2XXException: FT_OTHER_ERROR` when the driver or permissions are missing —
that is an environment problem, not "no devices attached".

If discovery finds nothing but the OS sees the port, address it directly with
`ps.Instrument.from_port(...)` using a stable path (`/dev/serial/by-id/...` on Linux); bare `COMn` and
`/dev/ttyACM0` names change across reboots.
