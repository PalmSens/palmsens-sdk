# Measurement patterns that are easy to get wrong

Full tutorials, including multiplexer setup and MethodSCRIPT, are in the docs and the
[examples directory](https://github.com/palmsens/palmsens-sdk/tree/main/python/examples).

## Callbacks receive batches, not points

`CallbackData` carries every point added since the last call. `data.start` indexes the first new point and
`data.index` the last; `data.x_array` / `data.y_array` hold the complete arrays. Use `data.last_datapoint()`
or `data.new_datapoints()` for the new points as dicts, and read `DataArray.unit` instead of assuming units.

Impedance techniques pass `CallbackDataEIS` instead, with the EIS dataset.

Extra recorded channels come from method flags such as `record_we_potential=True`. The callback then fires
once per recorded quantity, so inspect `data.y_array` to tell them apart.

## Aborting on a threshold

Abort from the callback as a separate task so the callback returns and the measurement unwinds
(`examples/measurement_abort.py`):

```python
def guard(data, mgr):
    if data.last_y >= threshold:
        _ = asyncio.create_task(mgr.abort())
```

## Idle and pretreatment status are async-only

`manager.on_receive_status(callback)` needs a running event loop. It fires about once per second while idle
and every 0.25 s during pretreatment, and returns a handle with `cancel()`. The callback receives
`ps.data.Status`.

## Multichannel

`InstrumentPool` / `InstrumentPoolAsync` run one method across the instruments in the pool and return one
measurement per channel. The async pool adds per-channel sequences through `pool.submit(coroutine, **kwargs)`.
Give each channel its own callback (`functools.partial(cb, channel=i)`) so per-channel output stays
attributable. `pool.connect()` takes retry attempts.

Hardware sync requires a multichannel instrument, the main (first) channel, and at least one follower, plus
`general={'use_hardware_sync': True}`. Start the followers first, then the main channel triggers the rest.

## Manual control

`set_cell(True)` / `set_potential()` / `set_current_range()` / `read_current()` inside a `ps.connect()`
block. Switch the cell off before leaving the block; leaving it energized is the common bug.
