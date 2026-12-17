---
name: pypalmsens-lablink
description: Control PalmSens Lablink hubs over the network with the pypalmsens.lablink module - discover a Lablink Hub or RackMount 16CH, log in, list and claim instruments or channels, start measurements that the hub runs on its own, pause/resume/abort them, collect stored measurements as xarray datasets, and follow live data through SignalR events. Use when code imports pypalmsens.lablink, or when the user mentions Lablink, Lablink Hub, RackMount, RM16, hub dashboard, claiming instruments over the network, or hub-stored measurement data.
compatibility: "pip install pypalmsens[lablink] (packaging, xarray, zeroconf) plus pypalmsens itself. The API is async-only and still stabilizing. PyPalmSens 2.4.0 supports Lablink server 1.2; live compatibility is checked against pypalmsens.lablink.SUPPORTED. Live events need a SignalR client such as signalrcore, which PyPalmSens does not provide."
license: LicenseRef-Modified-BSD-3-Clause-PalmSens
---

# Lablink Hub and RackMount 16CH

`pypalmsens.lablink` talks to a Lablink server over HTTP. Unlike direct instrument control, the hub owns
execution: it runs the measurement, buffers the data and stores the result, so a measurement survives your
client disconnecting. Everything in this module is async.

## Getting a session

```python
import asyncio
from pypalmsens import lablink


async def main():
    hub = lablink.Instance('https://192.168.0.123/')  # explicit IP is the reliable choice
    info = await hub.get_info()  # name, version, serial_number, model
    session = await hub.login('alice', 'password')
    instruments = await session.list_instruments()
```

If the address is unknown, discover over mDNS (same subnet required):

```python
devices = await lablink.discover(timeout=10, ip_version='v4')
hub = lablink.Instance(f'http://{devices[0]["addresses"][0]}')
```

`lablink.local` only answers for one hub when several share a network, and a hub in Wi-Fi hotspot mode is
not advertised at all (it is reachable at `http://192.168.77.1`). The RackMount specifics, including how to
read its IP, are in [references/rackmount.md](references/rackmount.md).

## Claim before you measure

A claim reserves an instrument for your session; it survives disconnecting and is released when the context
manager exits, including on error.

```python
async with instrument.claim() as claim:
    job = await claim.start_measurement(method=method)  # returns immediately
    measurement = await job  # waits for the run
    data = await measurement.get_data()  # xarray.Dataset
```

Several channels at once with one claim batch:

```python
async with session.claim(instruments) as claims:
    jobs = await claims.start_measurement(method=method)
    results = await jobs  # Measurement on success, the exception on failure, per instrument
```

Fire-and-forget: `claim = await instrument.claim(auto_release=True)`, start the measurement, note
`job.guid`, and exit. The hub finishes, stores, and releases. Fetch later with
`session.get_measurement_data(guid)` or `Instrument.get_active_measurement()`.

Method classes are the same as for direct control (see the `pypalmsens` skill), but the hub does not
implement all of them. Ask at runtime rather than assuming: `method.supports(...)`,
`instrument.get_capabilities()`, and expect a per-channel exception in a batch run. Support status changes
with hub firmware, so the current list lives in the docs, not here. Known gaps to check for: the `Fast*`
techniques, the corrosion presets, the impedance stage of `MixedMode`, multiplexer, bipot, triggers, and
hardware sync.

## Things that differ from direct instrument control

- The hub executes the method; there are no per-point callbacks. Follow live data with SignalR events
  instead ([references/lablink-api.md](references/lablink-api.md)).
- `power_frequency` on the method raises `ValueError`; set the mains frequency through
  `claim.configure(mains_frequency=50)` instead (also `signal_train` and `multichannel_role` there).
- Results are references into the hub's database (`Measurement` by GUID), not local objects. Data comes
  back as `xarray.Dataset`, or `xarray.DataTree` for stacked runs.
- Channels are instruments: on a RackMount you get one `Instrument` per channel, identified by module
  serial number.
- Hardware sync is only partially supported: channel roles can be configured, but the hub ignores the sync
  flag, so channels do not start simultaneously.

## Shared-state caution

A hub is usually shared. Claims are reservations, not locks, and any user can release any claim from the
dashboard. Before claiming or starting a measurement on a hub other users might be using, confirm with the
user which channels are theirs, and never force-claim. Abort only jobs your own client started. Credentials
belong in the environment or a config file, never in committed code.

## Reference files

| File | Read it when |
|---|---|
| [references/lablink-api.md](references/lablink-api.md) | You need the object model, behaviour that differs per call, or SignalR event names |
| [references/rackmount.md](references/rackmount.md) | RackMount 16CH specifics: finding the IP, channel-to-connector mapping, multi-channel runs, sync wiring |

Docs: <https://dev.palmsens.com/python/latest/_attachments/lablink/> — including the support-status page for
server-version compatibility and per-technique mapper coverage. The Lablink API is still changing, so verify
names against the installed package with `help(lablink.Session)` before relying on a signature, and compare
the hub's reported version against `lablink.SUPPORTED`.
