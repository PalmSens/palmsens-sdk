# Concepts

The Lablink API uses a small vocabulary consistently. Once the pattern is clear, the rest of the reference follows from it.
For a worked example, see the [Lablink introduction](./index.md).

## References, handles, and data

API objects fall into three groups.

**References** point at something on the hub. An [Instrument][pypalmsens.lablink.Instrument] or a [Measurement][pypalmsens.lablink.Measurement] carries an identifier, either a serial number or a GUID. References are cheap to construct, but need to be resolved with a live session. [Instance][pypalmsens.lablink.Instance] is the exception. It holds an address and is used as an entry-point to the session.

**Handles** have a lifecycle. A [Session][pypalmsens.lablink.Session] holds an authenticated connection, an [InstrumentClaim][pypalmsens.lablink.InstrumentClaim] holds a reservation, a [MeasurementJob][pypalmsens.lablink.MeasurementJob] tracks a measurement in progress.

**Data** represent an [xarray.Dataset][] or [xarray.DataTree][], fetched from a [Measurement][pypalmsens.lablink.Measurement].

For example:

```python
# Instance -> address
instance = Instance('http://lablink.local')

# Session -> handle
session = await instance.login('test', 'test')

# list[Measurement] -> references
measurements = await session.list_measurements()

# xarray.Dataset -> the actual data
data = await measurements[0].get_data()
```

## Type vocabulary

**References** point at something on the hub. They carry an identifier and
resolve it on access.

| Type | What it represents | Obtained from |
| :--- | :--- | :--- |
| [Instance][pypalmsens.lablink.Instance] | Address plus metadata | `Instance(url)` |
| [Instrument][pypalmsens.lablink.Instrument] | One instrument by serial number | `session.list_instruments()` |
| [Measurement][pypalmsens.lablink.Measurement] | One stored measurement by GUID | `job`,<br>`session.list_measurements()`,<br>`session.get_measurement(guid)`,<br>`instrument.get_active_measurement()` |

**Handles** have a lifecycle. You acquire them, use them, and release them.

| Type | What it represents | Obtained from |
| :--- | :--- | :--- |
| [Session][pypalmsens.lablink.Session] | Authenticated connection,<br>owns the other objects | `instance.login(user, password)` |
| [InstrumentClaim][pypalmsens.lablink.InstrumentClaim] | Claim on one instrument | `instrument.claim()` |
| [InstrumentClaimBatch][pypalmsens.lablink.InstrumentClaimBatch] | Claims on several instruments at once | `session.claim(instruments)` |
| [MeasurementJob][pypalmsens.lablink.MeasurementJob] | Measurement in progress | `claim.start_measurement(method)` |
| [MeasurementJobBatch][pypalmsens.lablink.MeasurementJobBatch] | Jobs started by one batch call | `claims.start_measurement(method)` |

**Data** represents the measurement data itself.

| Type | What it represents | Obtained from |
| :--- | :--- | :--- |
| `xr.Dataset` | Data from a single run | `measurement.get_data()`,<br> `session.get_measurement_data(guid)` |
| `xr.DataTree` | Data from stacked or repeated runs | `measurement.get_data()`,<br> `session.get_measurement_data(guid)` |

Every call in the *Obtained from* column is awaited, with the exception of
`Instance(...)`. The `await` is omitted here so the tables stay readable. For
example:

```python
session = await instance.login(user, password)
instruments = await session.list_instruments()
```

References (serial numbers, GUIDs) are persistant as an identifier, not the object.
If you reconnect to the Lablink you can find your instrument or measurement using the serial number or GUID. So store a GUID or a serial number rather than the reference that carried it.

Live data during a measurement is outside this object model. The hub pushes
events over a SignalR hub. See [event management](./events.md).

## Lifecycle of a measurement

You can obtain a `Measurement` in four diferrent ways, shown below. A job, and `get_active_measurement`, refer to a measurement that is still running. The stored list and a GUID lookup refer to what the hub has already recorded. All four lead to the same The GUID. An active measurement keeps its GUID after the measurement has finished.

```mermaid
flowchart TD
    U["url"] -- "Instance(url)" --> I[Instance]
    I -- login --> S[Session]

    S -- list_instruments --> IN[Instrument]
    IN -- claim --> C[InstrumentClaim]
    C -- start_measurement --> J[MeasurementJob]
    J -- await --> MR[Measurement]

    S -- list_measurements --> MR
    S -- "get_measurement(guid)" --> MR
    IN -- get_active_measurement --> MR

    MR -- get_data --> P["xr.Dataset / DataTree"]
```

Starting a measurement does not block. `claim.start_measurement()` begins the measurement on the server and returns a [MeasurementJob][pypalmsens.lablink.MeasurementJob] immediately. This allows PyPalmSens to run many instruments concurrently. When to wait is a decision for the caller:

```python
job = await claim.start_measurement(method)   # returns immediately
# ... start further measurements, perform other work ...
measurement = await job                       # blocks until finished
data = await measurement.get_data()
```

The measurement runs whether or not the job is awaited. The hub completes it and stores the result independently of the client. `job.guid` is persistant, so `await session.get_measurement(guid)` recovers a live reference at any later point, including after a restart. You can await the job, but you do not have to: you can use the GUID to retrieve the same [Measurement][pypalmsens.lablink.Measurement].

## Disconnecting during a measurement

Once a measurement has started, the hub executes it independently. Closing the client, terminating the process, or losing the network connection does not stop it. The measurement result is stored on the hub when it finishes.

There is also no handle that reattaches to a measurement the current session did not start. `await job` is not available across a reconnect. After reconnecting, there are three options to get to the active measurement:

- [`Instrument.get_active_measurement`][pypalmsens.lablink.Instrument.get_active_measurement] returns a [Measurement][pypalmsens.lablink.Measurement] reference for the measurement the channel is running, from which the `guid` can be read. It raises [NoActiveMeasurementError][pypalmsens.lablink.NoActiveMeasurementError] when the channel is idle.
- Live points and the completion event can be followed over the instrument's SignalR hub. See [event management](./events.md).
- The stored result can be fetched by GUID with `await session.get_measurement(guid)` followed by `get_data()`.

The claim, rather than the measurement, reserves an instrument for a client. Claims stay active after a disconnect. Instruments remain claimed until released. Any user can release any claim from the Lablink dashboard.

## Claims

An [InstrumentClaim][pypalmsens.lablink.InstrumentClaim] marks an instrument as reserved for the session. A claim is a courtesy rather than a lock. Claiming from the dashboard reserves the instrument for that account, but nothing enforces the reservation.

A claim can be held as a context manager or released explicitly.

```python
async with instrument.claim() as claim:
    job = await claim.start_measurement(method)
    measurement = await job
# released here, regardless of how the block exits
```

The context manager is preferable, since it releases on failure as well. For a claim that must outlive a block, such as a long experiment, claim without it and release by hand:

```python
claim = await instrument.claim()
# ... use the instrument ...
await claim.release()
```

For fire-and-forget measurements, `await instrument.claim(auto_release=True)` releases the claim server-side when the measurement ends. If you pass `auto_release=True`, don't also release the claim yourself.

If you forget to release a claim, the instrument stays claimed even after your client exits. Release it from a new session:

```python
await instrument.claim().release()
```

`instrument.claim()` only builds the handle, so awaiting `release()` frees the existing claim without claiming again. Any user can also release any claim from the dashboard.

## Batches

Operations come in singular and plural pairs. The singular form lives on the object (`instrument.claim`, `claim.start_measurement`). The plural form lives on the session and applies to every item at once.

```python
async with session.claim(instruments) as claims:    # one call claims all
    batch = await claims.start_measurement(method)  # one job per instrument
    results = await batch                           # waits for all of them
```

This changes the measurement lifecycle:

```mermaid
flowchart TD
    S[Session] -- "claim(instruments)" --> CB[InstrumentClaimBatch]
    CB -- "start_measurement(method)" --> JB[MeasurementJobBatch]
    JB -- await --> R["Measurement per instrument"]
```

A batch is a `Sequence` of the individual objects, so the plural call is a convenience rather than a requirement. The individual claims or jobs can be handled one at a time.

Each batch call is all-or-nothing: all instruments must succeed. If one instrument fails, the hub refuses the whole batch and the call raises instead of returning partial results. Failures become per-instrument only once awaited:

- `await batch` waits on each job independently and returns one entry per instrument: a [Measurement][pypalmsens.lablink.Measurement] on success, or the exception that job raised. One failed job does not abort the others. Polling is tuned with `await batch.wait(initial=..., cap=..., timeout=...)`.
- [InstrumentClaimBatch.release][pypalmsens.lablink.InstrumentClaimBatch.release] releases every claim, as does leaving the context manager block.
- [Session.start_measurement][pypalmsens.lablink.Session.start_measurement] returns a plain `list[MeasurementJob]` instead of a batch object, with the same all-or-nothing start. Gather the jobs to preserve per-instrument failures:

    ```python
    import asyncio

    results = await asyncio.gather(*jobs, return_exceptions=True)
    ok     = [r for r in results if not isinstance(r, BaseException)]
    failed = [r for r in results if isinstance(r, BaseException)]
    ```

## Conventions

- Methods that perform I/O over the network are `await`-able. Local data (metadata on a reference, properties on a [MeasurementJob][pypalmsens.lablink.MeasurementJob]) are plain attributes.
- `list_*` methods return references.
- Cached properties (`instance.info`, `session.info`, `session.instruments`, `instrument.info`) hold the result of the most recent call and may be stale or empty. Refresh them with the matching getter: `get_info()`, `get_instruments()`, `get_instrument_info()`, `get_active_measurement()`.
- All objects have `repr`: `print(x)` shows the serial number, GUID, or address.
