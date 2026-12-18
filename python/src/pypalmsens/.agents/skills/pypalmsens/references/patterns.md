# Measurement patterns that are easy to get wrong

Full tutorials, including multiplexer setup and MethodSCRIPT, are in the docs and the
[examples directory](https://github.com/PalmSens/palmsens-sdk/tree/main/python/examples).

## Callbacks receive batches, not points

`CallbackData` carries every point added since the last call. `start` is the index of the
first new point, `index` the last; `x_array` / `y_array` hold the **complete** arrays, so
slice from `start` or use the helpers:

- `data.last_datapoint()` → `{'index', 'x', 'y'}` of the newest point.
- `data.new_datapoints()` → generator of `{'x', 'y', 'index'}` since the previous call.
- `data.last_x` / `data.last_y` → shorthand for the newest values.

Read `DataArray.unit` and `DataArray.quantity` instead of assuming units (currents are µA,
potentials V, times s).

EIS techniques pass `CallbackDataEIS` instead. It has no `y_array`: the payload is
`data.data` (a `DataSet`), plus the same `start`, `index`, `id` and `last_datapoint()` /
`new_datapoints()` helpers.

`data.id` is the **curve identifier**. Additional recorded channels — enabled by method
flags such as `record_we_potential=True`, `record_auxiliary_input=True`,
`record_cell_potential=True` — arrive as separate curves with distinct `id` values. Route on
`data.id` (and confirm with `quantity`/`unit`), never by inspecting the y values.

## Aborting on a condition

Callbacks are synchronous but `abort()` is a coroutine, so the callback can only set a flag —
a supervisor loop does the awaiting:

```python
# inside async with await ps.connect_async() as mgr:
mgr.on_curve_new_data(on_batch)      # sync: sets state["stop"], nothing else
task = asyncio.create_task(mgr.measure(method))
while not task.done() and not state["stop"]:
    await asyncio.sleep(0.1)
if state["stop"]:
    await mgr.abort()
measurement = await task             # partial result, still valid
```

Async-only (no event loop in blocking `ps.connect()`). Stopping lags by up to the poll interval
plus one callback batch — check every batch, poll fast. If extra channels are recorded, gate on
`data.id` so an auxiliary curve can't trip the condition.

## Idle and pretreatment status are async-only

`manager.on_receive_status(callback)` uses thread-safe scheduling and needs a running event
loop, so it works only on `InstrumentManagerAsync` / `InstrumentManagerAsync` inside an
`async with` block. It fires roughly **once per second while idle and every 0.25 s during
pretreatment**, and returns an `EventHandle` — call `.cancel()` when done. The callback
receives `ps.data.Status` (`device_state`, `pretreatment_phase`, `potential`, `current`, …).

## Multichannel

`InstrumentPool` (blocking) and `InstrumentPoolAsync` run one method across every instrument
in the pool and return one measurement per channel. The async pool adds per-channel sequences
via `pool.submit(func, **kwargs)`: `func` takes an `InstrumentManagerAsync` as its first
argument, and the remaining kwargs are forwarded.

- Pass a per-channel callback (`functools.partial(cb, channel=i)`) so output stays attributable.
- `pool.connect()` accepts a retry count — raise it for flaky USB enumeration.
- `pool.add(manager)` / `pool.remove(manager)` adjust membership; the pool can be built from
  `ps.discover()` results or from explicit `InstrumentManagerAsync` objects.

Hardware sync needs *all* of: one multichannel instrument only; the first channel in the
pool; at least two channels; and `general={'use_hardware_sync': True}` on the method
(MethodSCRIPT: `set_channel_sync 1` in the script). Channels then wait until channel 1's
hardware trigger fires.

## Manual control

`set_cell(True)` / `set_potential()` / `set_current()` / `set_current_range()` /
`read_current()` inside a `ps.connect()` block.

- **Switch the cell off before leaving the block.** Leaving it energized is the common bug.
- `set_current()` switches the instrument into galvanostatic mode; call
  `set_mode('potentiostatic')` to get back, or `set_potential()` will not do what you expect.
- Use `supported_current_ranges()` / `supported_potential_ranges()` rather than guessing a
  range string; unsupported ranges raise.
