# Lablink object model

Names from `pypalmsens.lablink` — re-check with `help(lablink.<name>)`: the API is not final and the
measurement-data API is still work in progress. Endpoints and events:
<https://dev.palmsens.com/python/latest/_attachments/lablink/>.

## Module surface

| Name | Role |
|---|---|
| `discover(ip_version='all', timeout=10)` | *async.* mDNS browse for `_lablink._tcp.local.`, same subnet only. Returns one dict per hub: `server` (hostname), `addresses`, and TXT fields `name`, `serial`, `version`. Empty list if nothing found. `ip_version` is positional — pass `timeout=` by keyword. |
| `Instance(address)` | A hub URL. `await get_info()` → `LablinkInfo(name, version, serial_number, …)` cached on `.info`, warns if outside `SUPPORTED`; `await login(user, pw)` → `Session`; `await register_new_user(user, pw)` where the hub allows it (no email stored — forgotten password = `delete_user` then re-register). |
| `Session` | `base_url`, `host`, `token`, `instruments` (cache — see below), `instrument_info`. `list_instruments()`, `list_measurements()`, `get_measurement(guid)`, `get_measurement_info()`, `get_measurement_data()`, `get_measurements_data()`, `list_users()`, `delete_user()`, `delete_measurements()`, `get_signalr_url()` (sync), `claim(instruments)`, `start_measurement(claims, method=…)`, `start_workflow(…)`, `release(…)`, `pause_measurement`/`resume_measurement`/`abort_measurement`, `skip_pre_measurement_stage`. |
| `Instrument` | One instrument or channel by serial: `serial_number`, `info` (raw record: `Model`, `DefaultInstrumentName`, `IsClaimed`, `ClaimOwnerUsername`), `get_info()`, `get_state()`, `get_capabilities()`, `get_active_measurement()` (raises `NoActiveMeasurementError`), `get_signalr_url()`, `claim(auto_release=False)`. |
| `InstrumentClaim` / `InstrumentClaimBatch` | Async context managers; release on exit, even on error. `start_measurement(method=…)`, `configure(mains_frequency=…, signal_train=…, multichannel_role=…)`, pause/resume/abort, manual control (`set_cell_state`, `set_potential`, `set_current`, ranges, bipot). |
| `MeasurementJob` | `guid`, `serial_number`, `claim`, `is_finished`. `await job` or `await job.result()` → `Measurement`; `pause()`, `resume()`, `abort()`. |
| `MeasurementJobBatch` | `guids`, `serial_numbers`, `claims`, `is_finished`. `await batch` (or `batch.wait()`) → one entry per job; `abort()`, `pause()`, `resume()`. |
| `Measurement` | A GUID, nothing more: `guid`, `info` (`MeasurementInfo | None`, stale after first fetch), `await get_info()`, `await get_data()` → `xarray.Dataset` (single run) or `xarray.DataTree` (stacked), `await delete()`. |
| `SUPPORTED` | Hub server versions this SDK supports. |
| Errors | `LablinkApiError` (base), `LablinkClientError` (4xx), `LablinkServerError` (5xx), `NoActiveMeasurementError`. |

## Things that bite

- **Detached references raise `ConnectionError`.** `Measurement.get_data()` / `get_info()` / `delete()`
  only work while the object is bound to a live session. After a restart, rebuild it:
  `measurement = await session.get_measurement(guid)`.
- `session.instruments` and `instrument.info` are whatever the last `list_instruments()` / `get_info()`
  returned — possibly stale or empty. Refresh before trusting them.
- **Awaiting a batch is per job.** The list holds a `Measurement` for each job that finished, or the
  exception that job raised. A *start* is all-or-nothing: a failed start raises and never yields a batch,
  so partial starts do not happen.
- Every run is stored on the hub, including other users' — `list_measurements()` returns more than yours.
- `await job` waits only in the session that started it; the claim outlives the block unless you use
  `claim(auto_release=True)` (the server releases when the measurement ends) or the `async with` exits.
- `resume()` applies only to a run you paused here — never needed after a disconnect.
- `power_frequency` is not supported on a Lablink method; use `configure(mains_frequency=...)`.
- Hardware sync does not work yet: the hub ignores `EnableHardwareSync`.

## Live data

No per-point callbacks — the hub pushes SignalR events, and PyPalmSens ships no SignalR client. Point
e.g. `signalrcore` at `session.get_signalr_url()` (lablink-wide) or `instrument.get_signalr_url()`
(instrument-scoped, `/hub?instrumentId=<serial>`) with an `Authorization: Bearer <session.token>` header,
and register handlers before `start()`.

Instrument events: `ReceiveMeasurementStarted`, `Finished`, `Aborted`, `Paused`, `ReceiveMeasurementStage`,
`ReceiveOCPDetermined`, `ReceiveDataSetStarted` (column layout), `ReceiveDataSetFinished`, `ReceiveData`
(values in layout order, same numbers as `get_data()`), `ReceiveNotification`. The lablink-wide hub adds
`ReceiveInstrumentAdded`/`Removed` and measurement events carrying the instrument serial. Build arrays by
pairing `ReceiveDataSetStarted`'s column names with `ReceiveData` values; integer arguments map onto
`MeasurementStage`, `ReadingStatus`, `TimingStatus`, `NotificationLevel`.
