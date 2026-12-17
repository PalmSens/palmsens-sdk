# Lablink object model

Names verified against `pypalmsens.lablink.__all__`; re-check with `help(lablink.<name>)` since the API is
still stabilizing. Endpoint and event detail is documented at
<https://dev.palmsens.com/python/latest/_attachments/lablink/>.

| Name | Role |
|---|---|
| `Instance(address)` | A hub at a URL. `await get_info()` fills `instance.info`; `await login(user, password)` → `Session`; `await register_new_user(...)` where the hub allows it. |
| `lablink.discover(timeout=..., ip_version=...)` | mDNS browse (same subnet). Returns dicts with `addresses`, `name`, `serial`, `version` from the TXT record. |
| `Session` | `list_instruments()`, `claim(instruments)`, `start_measurement(claims, method=...)`, `list_measurements()`, `get_measurement(guid)`, `get_measurement_data(ref)`, `get_measurements_data(refs)`, `get_signalr_url()`, `token`, user and measurement deletion. |
| `Instrument` | One instrument or channel by serial number: `get_info()`, `info`, `claim(auto_release=False)`, `get_state()`, `get_capabilities()`, `get_active_measurement()`, `get_signalr_url()`. |
| `InstrumentClaim` / `InstrumentClaimBatch` | Async context managers that release on exit, even on error. `start_measurement(method=...)`, `configure(mains_frequency=..., signal_train=..., multichannel_role='main'/'follower')`, pause/resume/abort, and manual control (`set_cell_state`, `set_potential`, `set_current`, ranges, bipot). |
| `MeasurementJob` / `MeasurementJobBatch` | The started run: `guid`, `is_finished`, `result`, `await job`, `pause()`, `resume()`, `abort()`. |
| `Measurement` | Reference into the hub database: `guid`, `get_info()`, `await get_data()` → `xarray.Dataset` (or `DataTree` for stacked runs), `delete()`. |
| `SUPPORTED` | Supported hub server version range; `get_info()` warns outside it. |
| Errors | `LablinkClientError`, `LablinkServerError`, `LablinkApiError`, `NoActiveMeasurementError`. |

## Things that bite

- `session.instruments` is the cached result of the last `list_instruments()` call; refresh before relying on it.
- `await jobs` on a batch returns a `Measurement` **or the exception** per instrument; a rejected channel
  does not abort the others, so check before fetching data.
- Every run is stored on the hub, including other users', so `list_measurements()` returns more than your own.
- `await job` only waits in the session that started it. Without `auto_release=True` the instrument stays
  claimed until you or the dashboard releases it.
- `power_frequency` on a method raises `ValueError`; use `configure(mains_frequency=...)`.

## Live data

There are no per-point callbacks. The hub pushes SignalR events, and PyPalmSens ships no SignalR client —
use e.g. `signalrcore` against `session.get_signalr_url()` or `instrument.get_signalr_url()` with an
`Authorization: Bearer <session.token>` header, registering handlers before `start()`.

Instrument events (on `/hub?instrumentId=<serial>): `ReceiveMeasurementStarted`, `Finished`, `Aborted`,
`Paused`, `ReceiveMeasurementStage`, `ReceiveOCPDetermined`, `ReceiveDataSetStarted` (column layout),
`ReceiveDataSetFinished`, `ReceiveData` (values in layout order, same numbers as `get_data()`),
`ReceiveNotification`. Plain `/hub` adds `ReceiveInstrumentAdded`/`Removed` and measurement events carrying
the instrument serial. Decode points by pairing `ReceiveDataSetStarted`'s column names with `ReceiveData`
values; integer arguments map onto `MeasurementStage`, `ReadingStatus`, `TimingStatus`, `NotificationLevel`.
