# First-ten-minutes failures

Beyond this table — per-instrument drivers, minimum firmware, USB interference — see
<https://dev.palmsens.com/python/latest/_attachments/installation/#compatibility> and
<https://dev.palmsens.com/python/latest/_attachments/measuring/#connection-issues>.

## Import and setup

| Symptom | Cause | Fix |
|---|---|---|
| `RuntimeError: Failed to create a .NET runtime (coreclr)` or `Can not determine dotnet root` on import | .NET runtime missing or not on PATH | Install .NET Runtime 10.0+; `dotnet --version` must succeed in the same shell you run Python from |
| `ModuleNotFoundError: pandas` / `matplotlib` | Neither is a declared dependency | `pip install pandas matplotlib` in the project environment |
| Lablink import error mentioning the `lablink` extra | Extra not installed | `pip install "pypalmsens[lablink]"` |
| `discover()` returns nothing, OS sees the port | Device not matched by VID/PID metadata, or needs a non-USB interface | `ps.Instrument.from_port('/dev/serial/by-id/...')` (Linux) / `'COM4'` (Windows) or `ps.Instrument.from_ip('192.168.0.123')` for a Nexus |
| No Bluetooth devices found | Bluetooth scanning is off by default, and Windows-only | `ps.discover(bluetooth=True)`; otherwise pair over USB or ethernet |

## Discovery, connection, permissions

| Symptom | Cause | Fix |
|---|---|---|
| `Permission denied` on `/dev/ttyACM0` | User not in `dialout` | Add the group, then **log out and back in** |
| `D2XXException: FT_OTHER_ERROR` from `ps.discover()` on Linux | FTDI D2XX library missing, or udev rules / permissions | Install the D2XX library, add the udev rules, add the user to `dialout`, re-login. Never read this as "no devices" |
| `Palmsens connection error: Device not recognized` | Channel was discovered and opened, then data transfer failed — usually USB interference during the handshake | Retry; use the original shielded cable; for a MultiPalmSens4 wait 30–60 s after powering on; use `pool.connect(attempts=…)`. USB is not guaranteed stable on every PC |
| `measure()` refuses because several devices are present | More than one instrument connected | `ps.discover()`, then pass `instrument=` explicitly, or use `InstrumentPool` |
| Device disappears between runs | Port assignment changes on reboot or replug | Re-discover each run, or use a stable path (`/dev/serial/by-id/...`) |

## Method validation and measurement

| Symptom | Cause | Fix |
|---|---|---|
| `ValidationError` with `Extra inputs are not permitted` | Parameter typo, or wrong name for the technique (`scanrate` vs `scan_rate`) | `sorted(ClassName.model_fields)`; see [techniques.md](techniques.md) |
| `ValidationError` listing valid range literals (`'100pA'`, `'1nA'`, …) | Range string not a supported literal | Use one of the listed strings |
| Method validates but the device rejects it | Instrument limits or unsupported technique | `method.capability_errors(device_type)` / `method.supports(device_type)` |
| `ValueError` when loading a `.pssession` | `load_measurement()` given a file with more than one measurement | `load_session_file()` and index |
| `TypeError` saving a measurement | Passed a list to `save_measurement()` | Use `save_session_file(path, measurements)` |
| Noisy or drifting measurements | Mains filter mismatch | `general={'power_frequency': 50}` or `60` for your region |
| Device rejects the method on an older instrument | Firmware below the per-model minimum | Check the compatibility table linked above; update firmware with PSTrace / MultiTrace |
