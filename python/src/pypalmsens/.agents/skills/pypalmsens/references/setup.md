# Preconditions

Per-instrument drivers, minimum firmware and Linux/FTDI detail:
<https://dev.palmsens.com/python/latest/_attachments/installation/#compatibility>.
What follows is only what to check before writing device code.

- Python 3.11+: `pip install pypalmsens`.
- .NET Runtime 10.0+. PyPalmSens wraps PalmSens .NET libraries and loads them at import time,
  so a missing runtime fails before any device code runs. The failure reads
  `RuntimeError: Failed to create a .NET runtime (coreclr)` or `Can not determine dotnet root`.
- Optional imports you must add yourself: `pandas` (`to_dataframe()`), `matplotlib` (`plot()`),
  `lablink` extra for hub work (`pip install pypalmsens[lablink]`). None are declared dependencies.
- Drivers depend on the instrument, not the platform. USB-serial (CDC) models — Nexus, PalmSens4,
  EmStat4S/M/T — need *no* driver on Linux/macOS; on Windows they take the optional `palmsens_cdc.inf`
  (EmStat4X: `palmsens_winusb.inf`). FTDI models — PalmSens1–3, EmStat1–3(+)/Go/Blue, MultiPalmSens4,
  EmStat4R, EmStat4 Go, EmStat Pico, Sensit — need D2XX on both platforms (Windows: PalmSens' FTDI
  driver, or generic D2XX).
- Windows driver install is usually already done: PSTrace/MultiTrace ships them, or run the
  [standalone driver installer](https://github.com/palmsens/palmsens-sdk/releases/download/drivers-5.12/PalmSens.Drivers.exe).
- Linux permissions: the user must be in the `dialout` group (`sudo usermod -a -G dialout $USER`),
  then log out and back in. FTDI devices additionally need udev rules; on Fedora also add
  `/usr/local/lib` to `/etc/ld.so.conf.d/local.conf` and re-run `ldconfig`.
- Bluetooth is not scanned by default, and Bluetooth discovery is Windows-only:
  `ps.discover(bluetooth=True)`.

## Verify

```bash
python -c "import pypalmsens as ps; print(ps.__version__, ps.__sdk_version__)"   # runtime loads
python -c "import pypalmsens as ps; print(ps.discover())"                        # devices visible
```

`scripts/preflight.py` runs these plus the group/driver/optional-dep checks and prints remediation hints.

Symptom → cause on Linux: `discover()` raising `D2XXException: FT_OTHER_ERROR` means the D2XX library
or permissions are missing on an FTDI device — an environment problem, not "no devices attached".
Likewise, "no devices" on a CDC device almost always means `dialout` membership is not active in the
current login session.

If discovery finds nothing but the OS sees the port, address it directly with
`ps.Instrument.from_port(port)` — using a stable path (`/dev/serial/by-id/...` on Linux); bare `COMn`
and `/dev/ttyACM0` names change across reboots.
