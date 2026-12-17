# First-ten-minutes failures

Everything beyond this table — USB connection interference and retries, firmware minimums, driver installers
per instrument — is covered in the docs at
<https://dev.palmsens.com/python/latest/_attachments/installation.html> and
<https://dev.palmsens.com/python/latest/_attachments/measuring.html#connection-issues>.

| Symptom | Cause | Fix |
|---|---|---|
| `RuntimeError: Failed to create a .NET runtime (coreclr)` or `Can not determine dotnet root` on import | .NET runtime missing or not findable | Install .NET Runtime 10.0+; `dotnet --version` should succeed |
| `D2XXException: FT_OTHER_ERROR` from `ps.discover()` on Linux | FTDI D2XX library or device permissions missing | Install `libftd2xx`, add udev rules, add the user to `dialout` and re-login. Do not read this as "no devices" |
| `Permission denied` on `/dev/ttyACM0` | User not in `dialout` | Add the group, then log out and back in |
| `discover()` returns nothing, OS sees the port | Metadata mismatch or Bluetooth device | Use `Instrument.from_port(...)` / `from_ip(...)`; Bluetooth needs `bluetooth=True` |
| `measure()` refuses because several devices are present | More than one instrument connected | Pass `instrument=` explicitly, or use `InstrumentPool` |
| `ValueError: File contains N measurements` | `load_measurement()` on a multi-measurement file | `load_session_file()` and index |
| `ModuleNotFoundError: pandas` / `matplotlib` | Not package dependencies | Install them in the project environment |
| `ImportError: pypalmsens.lablink requires ...` | Lablink extra missing | `pip install "pypalmsens[lablink]"` |
| `ValidationError: Extra inputs are not permitted` | Parameter typo or wrong technique (`scanrate` vs `scan_rate`) | Check `sorted(ClassName.model_fields)` |
| `ValidationError: Input should be '100pA', '1nA', ...` | Range string is not a valid literal | Use an exact range string |
| Method validates but the device rejects it | Instrument limits | `method.capability_errors(device_type)` |
| Noisy measurements | Mains filter mismatch | `general={'power_frequency': 50}` or `60` |
| Device disappears between runs | Port assignment is not stable | Re-discover each run, or use `/dev/serial/by-id/...` |
