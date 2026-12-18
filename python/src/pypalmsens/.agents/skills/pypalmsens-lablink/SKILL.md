---
name: pypalmsens-lablink
description: "Control PalmSens Lablink hubs over the network with the pypalmsens.lablink module: discover a Lablink Hub or RackMount 16CH, log in, list and claim instruments or channels, start measurements the hub runs on its own, pause/resume/abort them, collect stored results as xarray datasets, and follow live data through SignalR events. Use when code imports pypalmsens.lablink, or when the user mentions Lablink, Lablink Hub, RackMount, RM16, the hub dashboard, claiming instruments over the network, or hub-stored measurement data."
compatibility: "pip install pypalmsens[lablink] (adds packaging, xarray, zeroconf) on top of pypalmsens. Async-only API, still stabilizing. PyPalmSens 2.4.0 targets Lablink server 1.2; live range is pypalmsens.lablink.SUPPORTED. Live events need a SignalR client such as signalrcore, which PyPalmSens does not provide."
license: BSD-3-Clause with a PalmSens device-use restriction. Full terms in LICENSE.
metadata:
  author: PalmSens
  version: "2.4.0"
---

# Lablink Hub and RackMount 16CH

`pypalmsens.lablink` talks to a Lablink server over HTTP. The hub owns execution: it runs the method,
buffers the data and stores the result, so a run survives your client disconnecting. Everything here is
async.

## Getting a session

```python
from pypalmsens import lablink


async def main():
    hub = lablink.Instance('https://192.168.0.123/')   # explicit IP is the reliable choice
    info = await hub.get_info()                        # name, version, serial_number, model
    session = await hub.login('alice', 'password')
    instruments = await session.list_instruments()
```

Address unknown? Discover over mDNS — same subnet required:

```python
# browses for `_lablink._tcp.local.` as the DNS-SD service type
devices = await lablink.discover(timeout=10)
hub = lablink.Instance(f'http://{devices[0]["addresses"][0]}')
```

`http://lablink.local` answers non-deterministically when several hubs share a network, and a hub in
Wi-Fi hotspot mode is not advertised at all (fixed address `http://192.168.77.1`). `get_info()` warns
when the hub's server version falls outside `lablink.SUPPORTED`. RackMount specifics — including how to
read its IP — are in [references/rackmount.md](references/rackmount.md).

## Claim before you measure

A claim reserves an instrument for your session. It survives disconnecting and is released when the
`async with` block exits, including on error.

```python
async with instrument.claim() as claim:
    job = await claim.start_measurement(method=method)   # returns immediately
    measurement = await job                               # wait for the run
    data = await measurement.get_data()                   # xarray.Dataset
```

`job.pause()` / `job.resume()` / `job.abort()` are async. `resume()` is only for a run you paused here —
never needed after a disconnect.

Several channels, one batch claim:

```python
async with session.claim(instruments) as claims:
    jobs = await claims.start_measurement(method=method)
    results = await jobs        # per instrument: the Measurement, or the exception
```

Fire-and-forget: `claim = await instrument.claim(auto_release=True)` (the *server* releases the claim when
the measurement ends), start the run, note `job.guid`, exit. Retrieve later with
`session.get_measurement(guid)` or `instrument.get_active_measurement()` (raises
`NoActiveMeasurementError` when nothing is running).

A `Measurement` object holds metadata only — GUID, name, timestamps, user. The arrays come from
`await measurement.get_data()`.

## What the hub does not implement

The method classes are the same as for direct control (see the `pypalmsens` skill), but Lablink does not
support all of them. Current gaps (server 1.2):

- **Not supported:** `FastCyclicVoltammetry`, `FastImpedanceSpectroscopy`,
  `FastGalvanostaticImpedanceSpectroscopy`, corrosion presets. (`FastAmperometry` *is* supported.)
- **Partial:** EIS and GEIS — base method works, but `scan_type` (time/potential scan),
  `frequency_type` (fixed frequency) and `MaxEqTime` do not; `MixedMode` — everything except the
  `Impedance` stage; `StrippingChronoPotentiometry` — `potential_range` missing.
- **Settings not implemented:** multiplexer, bipot, triggers, save-to-internal-storage, droplet detection,
  data processing. Hardware sync does not work at all.

Check at runtime rather than trusting this list, which moves with hub firmware:
`instrument.get_capabilities()`, and the support-status page linked below.

## Differences from direct instrument control

- **No per-point callbacks.** The hub executes; follow live data with SignalR events
  ([references/lablink-api.md](references/lablink-api.md)). Events need a JWT bearer token, arrive on
  `/hub?instrumentId=<serial>` (instrument-scoped) or `/hub` (general), and `ReceiveData`,
  `ReceiveMeasurementStarted/Finished/Aborted/Paused/Stage`, `ReceiveOCPDetermined`, `ReceiveDataSet*`
  and `ReceiveNotification` are all live.
- **`power_frequency` on the method is not supported.** Set mains frequency per claim instead:
  `await claim.configure(mains_frequency=50)` — also accepts `'auto'`, plus `signal_train`
  (`'lowspeed' | 'highspeed' | 'maximumrange'`) and `multichannel_role`
  (`'standalone' | 'main' | 'follower'`).
- **Results are hub-side references**, not local objects. Data comes back as `xarray.Dataset`, or
  `xarray.DataTree` for repeated/stacked runs.
- **Channels are instruments:** on a RackMount you get one `Instrument` per channel, identified by module
  serial number.
- **Hardware sync is not supported yet** — the hub ignores the `EnableHardwareSync` flag. Channel roles
  can still be configured, but channels will not start simultaneously.

## Shared-state caution

A hub is usually shared, and **every account has the same rights** — there is no admin role, so any user
can claim instruments, browse every stored measurement (including other users') and delete other users.
Claims are reservations, not locks, and any user can release any claim from the dashboard. Before
claiming or measuring on a hub others may be using, confirm with the user which channels are theirs, and
never force-claim. Abort only jobs your own client started. Credentials belong in the environment or a
config file, never in committed code.

## Reference files

| File | Read it when |
|---|---|
| [references/lablink-api.md](references/lablink-api.md) | You need the object model, per-call differences, or SignalR event names and payloads |
| [references/rackmount.md](references/rackmount.md) | RackMount 16CH: finding the IP, channel-to-connector mapping, multi-channel runs, sync wiring |

Docs: <https://dev.palmsens.com/python/latest/_attachments/lablink/> · support status and mapper coverage:
<https://dev.palmsens.com/python/latest/_attachments/lablink/status/>. The Lablink API is not final —
verify names against the installed package with `help(lablink.Session)` before relying on a signature,
and compare the hub's reported version against `lablink.SUPPORTED`.
