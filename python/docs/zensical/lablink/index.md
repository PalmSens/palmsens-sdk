# Lablink

!!! warning "Work in progress"

    Lablink support is currently being developed and not in a usable state for production environments. More details coming soon!

!!! note "Lablink API not final"

    Although the examples here should mostly hold up, method names and signatures may change in future versions. Keep an eye on the [changelog](../releases).

The [pypalmsens.lablink][] module lets you connect to a Lablink server and control the instruments attached to it.
You can use it to list instruments, claim them, start measurements, and retrieve previously recorded data.

Everything in this module is async, so its calls are awaited.

The device itself - installation, the dashboard, network settings and user management - is covered by the [Lablink Hub operator's manual](https://www.palmsens.com/knowledgebase-article/lablink-hub-operators-manual/).

## Connecting to an instance

A Lablink [instance][pypalmsens.lablink.Instance] is a server, identified by an address, that manages one or more instruments.

### Discovering instances

[pypalmsens.lablink.discover][] browses the network for Lablink hubs and returns one dictionary of properties per device:

```python
devices = await lablink.discover(timeout=10)

for device in devices:
    print(device['name'], device['addresses'])
# My Lablink ['192.168.1.42']
```

The dictionaries carry the host name, the addresses, and the advertised TXT fields such as `name`, `serial` and `version`.
An [Instance][pypalmsens.lablink.Instance] is built from one of those addresses:

```python
hub = lablink.Instance(f'http://{devices[0]["addresses"][0]}')
```

Discovery is mDNS, so a hub has to be on the same subnet as this host.
A hub in Wi-Fi hotspot mode is not advertised at all: it is reachable only at its fixed address `192.168.77.1`, so address it directly.

### Connecting to a known instance

If you already know the address of the server, create an [Instance][pypalmsens.lablink.Instance] directly. On the LAN a hub answers at its mDNS name; a development server runs locally:

```python
hub = lablink.Instance('http://lablink.local')
local = lablink.Instance('https://127.0.0.1/')
```

A newly created instance only knows its address. Call [get_info][pypalmsens.lablink.Instance.get_info] to fetch its metadata, which is also cached on [Instance.info][pypalmsens.lablink.Instance.info]:

```python
info = await local.get_info()
# LablinkInfo(name='My Lablink', version='1.2.0', special_version='Standard', os_version='Fedora Linux 43 (WSL)', model='WSL', serial_number='SERIAL_NUMBER', is_measuring=False)

print(local.info.name, local.info.version, local.info.serial_number)
# My Lablink 1.2.0 SERIAL_NUMBER
```

The serial number matches the sticker on the bottom of the hub, so it is how you pick the right one out of several.
`get_info()` warns when the hub reports a server version outside the range this SDK supports, given by `pypalmsens.lablink.SUPPORTED`.

## Logging in

Log in with a username and password to get a [Session][pypalmsens.lablink.Session]:

```python
session = await local.login('Alice', 'hunter2')
```

The session is your entry point for everything that follows: listing instruments, claiming them, starting measurements, and retrieving data.

A session belongs to one user account, and every account has the same rights: Lablink has no admin role, so any user can claim instruments, browse stored data and delete other users.

## Registering a new user

If this is enabled on the server, you can register as a new user via the API:

```python
await local.register_new_user('Bob', 'badpassword')
```

Registering is normally done in the browser at `lablink.local` while the hub is set up.
The hub stores no email address or phone number, so a forgotten password cannot be recovered: delete the user with [delete_user][pypalmsens.lablink.Session.delete_user] and register the same name again.

## Instruments

A session keeps track of the instruments attached to its Lablink instance. The [Session.instruments][pypalmsens.lablink.Session.instruments] property holds the result of the most recent [list_instruments][pypalmsens.lablink.Session.list_instruments] call, and may be stale or empty.

```python
instruments = await session.list_instruments()
instrument, *_ = instruments
```

An [Instrument][pypalmsens.lablink.Instrument] references an instrument by its serial number. You can query the information you need to identify it:

```python
print(instrument.serial_number)
# SERIAL_NUMBER
```

`instrument.info` holds the raw instrument record from the hub - `Model`, `DefaultInstrumentName`, `IsClaimed`, `ClaimOwnerUsername`, and so on - as populated by the most recent `list_instruments()` or `get_instrument_info()` call, so it may be stale.

### Claiming instruments

Before an instrument can be used for a measurement, you must claim it. A claim marks the instrument as reserved for your session: other users cannot use it, and it stays claimed after you disconnect. It is a reservation rather than a hard lock - any user can release any claim from the Lablink dashboard - and claiming from the dashboard does the same thing, which is how you reserve a channel for a long experiment.

Use [Instrument.claim][pypalmsens.lablink.Instrument.claim] and the returned [InstrumentClaim][pypalmsens.lablink.InstrumentClaim] as an async context manager. The claim is released when the `async with` block exits:

```python
async with await instrument.claim() as claim:
    # only this session can use the instrument here
    ...

```

To claim several instruments at once, use [claim][pypalmsens.lablink.Session.claim]:

```python
async with session.claim(instruments) as claims:
    ...

```

The returned [InstrumentClaimBatch][pypalmsens.lablink.InstrumentClaimBatch] releases every claim when the block exits.

## Starting a measurement

Start a measurement on a claimed instrument with [InstrumentClaim.start_measurement][pypalmsens.lablink.InstrumentClaim.start_measurement]:

```python
method = ps.CyclicVoltammetry()
job = await claim.start_measurement(method=method)
```

The call returns immediately with a [MeasurementJob][pypalmsens.lablink.MeasurementJob]: the hub takes over execution, so the measurement keeps running when your client disconnects, and everything it records is stored on the hub. Await the job to wait for the measurement and get a [Measurement][pypalmsens.lablink.Measurement] reference to the stored result:

```python
measurement = await job
```

You can [pause][pypalmsens.lablink.MeasurementJob.pause], [resume][pypalmsens.lablink.MeasurementJob.resume], and stop the measurement early with [abort][pypalmsens.lablink.MeasurementJob.abort].

```python
await job.pause()
await job.resume()
await job.abort()
```

`resume()` continues a measurement you paused here; it is not needed after a disconnect, because the hub has kept running on its own.

To measure on several instruments at once, use [Session.start_measurement][pypalmsens.lablink.Session.start_measurement] with a list of claims. It returns one [MeasurementJob][pypalmsens.lablink.MeasurementJob] per instrument.

## Previous measurements

A session can also look up measurements that were recorded before. Every measurement run through Lablink is stored on the hub, with no setting to turn that off, so this includes measurements started by other users. Use [list_measurements][pypalmsens.lablink.Session.list_measurements] to get a list of [Measurement][pypalmsens.lablink.Measurement] objects:

```python
measurements = await session.list_measurements()
measurement, *_ = measurements
```

A GUID you kept from an earlier run works just as well: [get_measurement][pypalmsens.lablink.Session.get_measurement] returns a reference to it, with its metadata already fetched.

## Measurement data

A reference only carries the measurement's metadata: GUID, name, creation and modification time, and the user who ran it. Fetch the full data with [get_data][pypalmsens.lablink.Measurement.get_data]:

```python
data = await measurement.get_data()
```

A single run comes back as an [xarray.Dataset][], a measurement with repeated or stacked runs as an [xarray.DataTree][].

The measurement data API is still work in progress.

## Complete example

```python
import asyncio

import pypalmsens as ps
from pypalmsens import lablink

async def main():
    method = ps.CyclicVoltammetry()

    local = lablink.Instance('https://127.0.0.1/')
    await local.get_info()
    session = await local.login('test', 'test')

    instrument, _* = await session.list_instruments()

    async with await instrument.claim() as claim:
        job = await claim.start_measurement(method=method)
        measurement = await job

    print(measurement)

    data = await measurement.get_data()
    print(data)

if __name__ == '__main__':
    asyncio.run(main())

```

## Hardware sync

!!! warning "Not supported yet"

    Hardware sync does not work on Lablink devices yet: the hub does not act on the `EnableHardwareSync` flag that PyPalmSens sends, and `HardwareSyncAllowed` is deprecated on the API side. The back-end team plans support for Lablink 1.3. The steps below describe the intended flow.

On multichannel devices that support it, hardware sync can be used to [synchronize measurements between multiple channels](../measuring.md#multichannel-measurements).
When synchronization is enabled the follower device will wait until the main channel enables synchronisation.
After that, the follower and main will synchronize their measurement loop start and iterations.

Your pool of instruments must contain:

* channels from a ([virtual](https://www.palmsens.com/nexus-as-a-multi-channel-instrument/)) [multichannel instrument](https://www.palmsens.com/knowledgebase-article/multichannel-potentiostat/)
* the first / main channel
* at least one follower channel

To start a measurement with hardware sync:

1. Enable hardware sync on the method with [`use_hardware_sync = True`][pypalmsens.settings.General.use_hardware_sync].
2. (optional) Configure the main/follower channels with [InstrumentClaim.configure][pypalmsens.lablink.InstrumentClaim.configure] and `multichannel_role='main'` or `'follower'`, for devices that support it. Multi-instrument devices cannot be configured, channel 1 is always the main channel.
3. Start the measurement on the follower channels. The instruments are prepared and put in a waiting state.
4. Start the measurement on the main channel. This will trigger the other instruments to start as well.
