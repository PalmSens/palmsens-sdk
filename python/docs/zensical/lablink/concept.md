# Concept

The Lablink API is built around a small, consistent vocabulary. Once you know the pattern, every part of the API follows it.
For the step-by-step walkthrough, see the [lablink introduction](./index.md).

## References, handles, and data

Every object the API gives you falls into one of three categories:

1. **References**: lightweight pointers to things that live on the Lablink server. A reference carries no measurement data — just an identifier (a GUID, serial, or address) and a link back to the [Session][pypalmsens.lablink.Session] it came from. They are cheap to create, cheap to hold, and cheap to print. But they are live, not snapshots: a reference only works while it is attached to a session, and a detached [Measurement][pypalmsens.lablink.Measurement] raises `ConnectionError` when you call one of its getters. The durable thing to store is the identifier, not the object.
2. **Handles**: live objects with capabilities and a lifecycle. They do things: a [Session][pypalmsens.lablink.Session] holds an authenticated connection, an [InstrumentClaim][pypalmsens.lablink.InstrumentClaim] holds a claim on an instrument, a [MeasurementJob][pypalmsens.lablink.MeasurementJob] tracks a running measurement.
3. **Data**: the payload itself. Actual measurement data comes back as an [xarray.Dataset][] or [xarray.DataTree][], fetched from a [Measurement][pypalmsens.lablink.Measurement].

```python
measurements = await session.list_measurements()   # list[Measurement] — cheap rows
data = await measurements[0].get_data()            # xr.Dataset — the actual data
```

Rule of thumb: if it's a [Session][pypalmsens.lablink.Session], an [InstrumentClaim][pypalmsens.lablink.InstrumentClaim] (or one of the batches), or a [MeasurementJob][pypalmsens.lablink.MeasurementJob], it's a live handle with a lifecycle you must release or await. If it's a pointer — [Instance][pypalmsens.lablink.Instance], [Instrument][pypalmsens.lablink.Instrument], or [Measurement][pypalmsens.lablink.Measurement] — you can hold onto it for as long as its session lives; what survives past that is the identifier. The payload itself is a bare xarray object, no Lablink wrapper.

## The type vocabulary

| Type | Category | What it is | How you get it |
|---|---|---|---|
| [Instance][pypalmsens.lablink.Instance] | Reference | A Lablink server: its address plus metadata | `Instance(url)`, or from an address that `await discover()` reports |
| [Session][pypalmsens.lablink.Session] | Handle | An authenticated connection to an instance. The root object — everything else hangs off it. | `await instance.login(name, password)` |
| [Instrument][pypalmsens.lablink.Instrument] | Reference | A pointer to an instrument (serial number) | `await session.list_instruments()` |
| [InstrumentClaim][pypalmsens.lablink.InstrumentClaim] | Handle | A lease on an instrument. While you hold it, other users leave that instrument alone. | `await instrument.claim()` |
| [InstrumentClaimBatch][pypalmsens.lablink.InstrumentClaimBatch] | Handle | A group of claims, acquired in one call and released together. | `session.claim(instruments)` |
| [MeasurementJob][pypalmsens.lablink.MeasurementJob] | Handle | A handle to a running measurement. Awaitable: `await job` blocks until it finishes and returns a [Measurement][pypalmsens.lablink.Measurement]. | `await claim.start_measurement(method)`, or `await session.start_measurement(claims, method=...)` |
| [MeasurementJobBatch][pypalmsens.lablink.MeasurementJobBatch] | Handle | The jobs started by one batch call. Awaitable: `await batch` waits for all of them. | `await claims.start_measurement(method)` |
| [Measurement][pypalmsens.lablink.Measurement] | Reference | A pointer to a stored measurement (its GUID) | `await job`, `await session.list_measurements()`, `await session.get_measurement(guid)`, `await instrument.get_active_measurement()` |
| `xr.Dataset` / `xr.DataTree` | Data | The actual measurement data | `await measurement.get_data()` |

A single measurement comes back as a `Dataset`; one with repeated or stacked runs comes back as a `DataTree`. The measurement data API is still work in progress.

Live points are not part of this object model: while a measurement runs, the server pushes events over a SignalR hub, see [event management](./events.md).

### Lifecycle of a measurement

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

The three edges into `Measurement` are the three ways to get a pointer: from a job you started, from the stored list, or by GUID after a reconnect. Only the first one implies a live measurement; the others read what the hub already holds.

The crucial design decision: starting a measurement returns immediately. `claim.start_measurement()` kicks the measurement off on the server and gives you a [MeasurementJob][pypalmsens.lablink.MeasurementJob] handle right away — it does not wait for the measurement to finish. This is what lets one workstation orchestrate many instruments at once. You decide when (or whether) to wait:

```python
job = await claim.start_measurement(method)   # returns immediately
# ... do other things, start more measurements ...
measurement = await job                       # blocks only now, until it finishes
data = await measurement.get_data()           # the payload
```

Even if you never await the job, the measurement still runs and the server keeps its own record. The GUID that the job carries is durable — store it, and you can turn it back into a live reference with `await session.get_measurement(guid)`, whether now or after a restart. `await job` is a convenience that lands on the same [Measurement][pypalmsens.lablink.Measurement].

## Disconnecting while a measurement runs

Once a measurement has started, the hub executes it on its own. Closing your client, killing the process, or losing the network does not stop it, and everything it records is stored on the hub when it finishes — with no setting to turn that off.

PyPalmSens does not offer a handle that re-attaches to a measurement in progress: there is no `await job` equivalent for a measurement that the current session did not start. After reconnecting you can:

- look up what a channel is running with [Instrument.get_active_measurement][pypalmsens.lablink.Instrument.get_active_measurement], which returns a [Measurement][pypalmsens.lablink.Measurement] reference for the measurement the channel is running — take the GUID from its `guid` — and raises [NoActiveMeasurementError][pypalmsens.lablink.NoActiveMeasurementError] when the channel is idle;
- follow live points and the finish event over the instrument's SignalR hub, see [event management](./events.md);
- fetch the stored result afterwards by GUID, with `await session.get_measurement(guid)` followed by `get_data()`.

Note that it is the claim, not the measurement, that ties an instrument to a client: a claim survives your disconnect, so after a crash the instrument stays claimed until it is released — and any user can release any claim from the Lablink dashboard. For a fire-and-forget run, claim with `auto_release=True` so the server releases the claim when the measurement ends, whether or not you are still connected.

## Claims: borrowing instruments

An [InstrumentClaim][pypalmsens.lablink.InstrumentClaim] marks an instrument as reserved for your session: other users leave it alone, and it stays reserved after you disconnect. It works like an open/close handle: you can hold it with an `async with` block, or release it by hand.

```python
async with await instrument.claim() as claim:
    job = await claim.start_measurement(method)
    measurement = await job
# claim released here, no matter what happened above
```

Prefer `async with`, which releases automatically even if an error occurs. For a claim that must outlive a block — a long experiment, the lifetime of an application — claim without the context manager and call `claim.release()` yourself:

```python
claim = await instrument.claim()
# ... use the instrument ...
await claim.release()
```

Two things to keep in mind:

- `instrument.claim(auto_release=True)` hands the release back to the server, which releases the claim once the measurement ends.
- a claim is a courtesy, not a lock. Any user can release any claim from the Lablink dashboard, and claiming there reserves the instrument for that user's account. Claims make it clear who is using what; they do not enforce access.

## Batches: many instruments at once

Operations come in singular/plural pairs. The singular lives on the object (`instrument.claim`, `claim.start_measurement`); the plural lives on the session and works on every item at once.

```python
async with session.claim(instruments) as claims:   # one call claims all
    batch = await claims.start_measurement(method) # one job per instrument
    results = await batch                          # waits for all of them
```

```mermaid
flowchart TD
    S[Session] -- "claim(instruments)" --> CB[InstrumentClaimBatch]
    CB -- "start_measurement(method)" --> JB[MeasurementJobBatch]
    JB -- await --> R["Measurement per instrument"]
```

A batch is a `Sequence` of the individual objects, so the plural call is only a convenience: you can always step down to the single claims or jobs and handle them one by one.

Plural calls are also all-or-nothing up front: every batch command asks the hub to refuse the whole batch if one instrument fails, and the call raises instead of handing you partial results. Failures become per-instrument only once you start waiting.

Notes on batches:

- [Session.claim][pypalmsens.lablink.Session.claim] claims all instruments in a single server call and returns an [InstrumentClaimBatch][pypalmsens.lablink.InstrumentClaimBatch]. Leaving the block releases every claim, as does `await batch.release()`.
- `claims` is itself a list of the individual [InstrumentClaim][pypalmsens.lablink.InstrumentClaim]s, so you can start a different measurement on each of them instead.
- [InstrumentClaimBatch.start_measurement][pypalmsens.lablink.InstrumentClaimBatch.start_measurement] returns a [MeasurementJobBatch][pypalmsens.lablink.MeasurementJobBatch]. A failed start raises, and you get no jobs at all. Once the jobs exist, `await batch` waits on each of them independently: one entry per instrument — a [Measurement][pypalmsens.lablink.Measurement] on success, the exception that job raised on failure — so one bad job does not abort the rest. Iterate the batch for the individual [MeasurementJob][pypalmsens.lablink.MeasurementJob]s, and pass polling options with `batch.wait(initial=..., cap=..., timeout=...)`.
- [Session.start_measurement][pypalmsens.lablink.Session.start_measurement] takes a list of claims and returns a plain `list[MeasurementJob]`: the same all-or-nothing start, just without the batch object. Gather the jobs yourself to keep waiting failures per instrument:

  ```python
  results = await asyncio.gather(*jobs, return_exceptions=True)
  ok      = [r for r in results if not isinstance(r, BaseException)]
  failed  = [r for r in results if isinstance(r, BaseException)]
  ```

## Conventions

- Async methods do I/O. Anything that talks to the server or an instrument is `await`-able. Anything cheap and local (metadata on a reference, properties on a [MeasurementJob][pypalmsens.lablink.MeasurementJob]) is a plain attribute.
- `list_*` methods return references. `session.list_measurements()` gives you pointers to rows. Call `.get_data()` on one to get the payload.
- Cached properties — `instance.info`, `session.info`, `session.instruments`, `session.instrument_info`, `instrument.info` — hold the result of the most recent call and may be stale. Call the getter to refresh.
- Data comes back as xarray. A finished measurement is an `xr.Dataset` (single run) or `xr.DataTree` (stacked runs) from `get_data()`.
- Everything prints usefully. `print(x)` shows the serial number, GUID, or address.
