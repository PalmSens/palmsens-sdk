# Lablink

The [pypalmsens.lablink][] module lets you connect to a Lablink server and control the instruments or channels attached to it.

The Lablink Python API works with these products:

- [Lablink Hub](https://www.palmsens.com/product/lablink-hub/)
- [RackMount 16CH](https://www.palmsens.com/product/rackmount-16ch/) (embedded Lablink Hub)

You can use it to list instruments, claim them, start measurements, and retrieve previously recorded data. The device itself (installation, the dashboard, network settings and user management) is covered by the [Lablink Hub operator's manual](https://www.palmsens.com/knowledgebase-article/lablink-hub-operators-manual/).

!!! note "Lablink API not final"

    Lablink is under active development. Although the examples here are expected to keep working, method names and signatures may change in future versions. Keep an eye on the [changelog](../releases/index.md) and [the support](./status.md) page.

## Connecting

A Lablink [instance][pypalmsens.lablink.Instance] is a server, identified by an address, that manages one or more instruments.

If you already know the Lablink's address, create an [Instance][pypalmsens.lablink.Instance] directly:

```pycon
>>> # By IP address (recommended)
>>> hub = lablink.Instance('https://192.168.0.123/')

>>> # Or, on the LAN, via the hub's mDNS name
>>> hub = lablink.Instance('http://lablink.local')
```

When multiple Lablinks share a network, only one of them will respond to `http://lablink.local`, and which one is non-deterministic. We therefore recommend specifying the IP address explicitly.

A newly created instance only knows its address. Call [get_info][pypalmsens.lablink.Instance.get_info] to fetch its metadata. The metadata is cached on [Instance.info][pypalmsens.lablink.Instance.info]:

```pycon
>>> info = await hub.get_info()
>>> info
LablinkInfo(name='RM16CHES4000', ...)

>>> hub.info.name, hub.info.version, hub.info.serial_number
('RM16CHES4000', '1.2.6', '4482602000000')
```

The serial number matches the sticker on the bottom of the hub, so you can use it to identify the correct one. [Instance.get_info][pypalmsens.lablink.Instance.get_info] warns when the hub reports a server version outside the range this SDK supports, given by `pypalmsens.lablink.SUPPORTED`.

### Discovering instances

If you do not know the address of your Lablink, you can use [pypalmsens.lablink.discover][] to browse the network for Lablink hubs. This returns one dictionary of properties per device:

```pycon
>>> devices = await lablink.discover(timeout=10)

>>> for device in devices:
...     print(device['name'], device['addresses'])
My Lablink ['192.168.0.123']
```

The dictionaries carry the host name, the addresses, and the advertised TXT fields such as `name`, `serial` and `version`.
An [Instance][pypalmsens.lablink.Instance] is built from one of those addresses:

```pycon
>>> hub = lablink.Instance(f'http://{devices[0]["addresses"][0]}')
```

Discovery uses mDNS, so a hub has to be on the same subnet as this host.
A hub in Wi-Fi hotspot mode is not advertised at all: it is reachable only at its fixed address `http://192.168.77.1`, so address it directly.

## Logging in

Log in with a username and password to get an authenticated [Session][pypalmsens.lablink.Session]:

```pycon
>>> session = await hub.login('Alice', 'hunter2')

```

The session is your entry point for listing, claiming, and managing instruments, starting measurements, user management, and retrieving data.

A session belongs to one user account, and every account has the same rights. Lablink has no admin role, so any user can claim instruments, browse stored data and delete other users.

## Registering a new user

If this is enabled on the server, you can register as a new user via the API:

```pycon
>>> await hub.register_new_user('Bob', 'badpassword')

```

Registering is normally done in the browser at `http://lablink.local` while the hub is set up.
The hub stores no email address, so a forgotten password cannot be recovered. The recommended solution is to delete the user with [delete_user][pypalmsens.lablink.Session.delete_user] and register the same name again.

## Instruments

A session keeps track of the instruments attached to its Lablink hub. The [Session.instruments][pypalmsens.lablink.Session.instruments] property holds the result of the most recent [list_instruments][pypalmsens.lablink.Session.list_instruments] call, and may be stale or empty.

```pycon
>>> instruments = await session.list_instruments()
>>> instruments
[Instrument(serial_number='ES4LR24O0001'),
 Instrument(serial_number='ES4LR24O0002'),
 Instrument(serial_number='ES4LR24O0003'),
 Instrument(serial_number='ES4LR24O0004'),
 ...
]
```

An [Instrument][pypalmsens.lablink.Instrument] references an instrument by its serial number. You can query the information you need to identify it:

```pycon
>>> instrument, *_ = instruments
>>> instrument.serial_number
'ES4LR24O0001'
```

`instrument.info` holds the raw instrument record from the hub: `Model`, `DefaultInstrumentName`, `IsClaimed`, `ClaimOwnerUsername`, etc. It is populated by the most recent [Session.list_instruments][pypalmsens.lablink.Session.list_instruments] or [Instrument.get_info][pypalmsens.lablink.Instrument.get_info] call, so it may be stale.

### Claiming instruments

Before an instrument can be used for a measurement, you must claim it. A claim marks the instrument as reserved for your session: other users cannot use it, and it stays claimed after you disconnect.

It is a reservation rather than a hard lock. Any user can release any claim from the Lablink dashboard. Claiming from the dashboard does the same thing, which is how you reserve a channel for a long experiment.

Use [Instrument.claim][pypalmsens.lablink.Instrument.claim] and the returned [InstrumentClaim][pypalmsens.lablink.InstrumentClaim] as an async context manager. The claim is released when the `async with` block exits:

```pycon
>>> async with instrument.claim() as claim:
...     # only this session can use the instrument here
...     ...

```

To claim several instruments at once, use [claim][pypalmsens.lablink.Session.claim]:

```pycon
>>> async with session.claim(instruments) as claims:
...     ...

```

The returned [InstrumentClaimBatch][pypalmsens.lablink.InstrumentClaimBatch] releases every claim when the block exits.

## Starting a measurement

Start a measurement on a claimed instrument with [InstrumentClaim.start_measurement][pypalmsens.lablink.InstrumentClaim.start_measurement]:

```pycon
>>> method = ps.CyclicVoltammetry()
>>> job = await claim.start_measurement(method=method)
>>> job
MeasurementJob(guid='8edcad19-9056-4adf-9761-e4990e6a5be6', serial_number='ES4LR24O3494')

```

The call returns immediately with a [MeasurementJob][pypalmsens.lablink.MeasurementJob]: the hub takes over execution, so the measurement keeps running when your client disconnects, and everything it records is stored on the hub. Await the job to wait for the measurement and get a [Measurement][pypalmsens.lablink.Measurement] reference to the stored result:

```pycon
>>> measurement = await job
>>> measurement
Measurement(guid='8edcad19-9056-4adf-9761-e4990e6a5be6')

```

You can [pause][pypalmsens.lablink.MeasurementJob.pause], [resume][pypalmsens.lablink.MeasurementJob.resume], and abort the measurement early with [abort][pypalmsens.lablink.MeasurementJob.abort].

```pycon
>>> await job.pause()
>>> await job.resume()
>>> await job.abort()

```

[resume][pypalmsens.lablink.MeasurementJob.resume] continues a measurement you paused here. It is not needed after a disconnect, because the hub has kept running on its own.

To measure on several instruments at once, use [Session.start_measurement][pypalmsens.lablink.Session.start_measurement] with a list of claims. It returns one [MeasurementJob][pypalmsens.lablink.MeasurementJob] per instrument.

### Fire-and-forget

You do not need to stay connected while a measurement runs. If you claim with `auto_release=True` you can start the measurement and can close the client. The Lablink will finish the run, save the result and release the claim when the measurement ends.

```pycon
>>> claim = await instrument.claim(auto_release=True)
>>> job = await claim.start_measurement(method=method)
>>> job.guid
'8edcad19-9056-4adf-9761-e4990e6a5be6'
>>> exit()

```

Make sure to keep the job's GUID. It uniquely identifies the stored result, so you can fetch it later when it is done using [Session.get_measurement_data][pypalmsens.lablink.Session.get_measurement_data].

You can also follow the run while it is still going if you connect from a different script using [Instrument.get_active_measurement][pypalmsens.lablink.Instrument.get_active_measurement]: it will have the same GUID.

Note that `await job` only waits in the session that started the measurement. Without `auto_release=True` the instrument stays claimed until you release it. See [disconnecting during a measurement](./concept.md#disconnecting-during-a-measurement).

## Previous measurements

A session can also look up measurements that were recorded before. Every measurement run through Lablink is stored on the hub, including measurements started by other users. Use [list_measurements][pypalmsens.lablink.Session.list_measurements] to get a list of [Measurement][pypalmsens.lablink.Measurement] objects:

```pycon
>>> measurements = await session.list_measurements()
>>> measurement, *_ = measurements

```

You can also use [get_measurement][pypalmsens.lablink.Session.get_measurement] to get a [Measurement][pypalmsens.lablink.Measurement] object by its GUID directly.

## Measurement data

A measurement only carries the measurement's metadata: GUID, name, creation and modification time, and the user who ran it. Fetch the full data with [get_data][pypalmsens.lablink.Measurement.get_data]:

```pycon
>>> data = await measurement.get_data()
>>> data
<xarray.Dataset> Size: 1kB
Dimensions:               (point: 21)
Coordinates:
  * point                 (point) int64 168B 0 1 2 3 4 5 6 ... 15 16 17 18 19 20
    applied_potential     (point) float64 168B -0.5 -0.4 -0.3 ... -0.3 -0.4 -0.5
Data variables:
    time_rel              (point) float64 168B 0.0 0.09998 0.2 ... 1.8 1.9 2.0
    timing_flag           (point) int8 21B 0 0 0 0 0 0 0 0 0 ... 0 0 0 0 0 0 0 0
    measured_current      (point) float64 168B 0.04017 0.03264 ... 0.0003125
    current_range         (point) float64 168B 0.0001 0.0001 ... 1e-06 1e-06
    current_reading_flag  (point) int8 21B 2 2 2 2 2 2 2 2 2 ... 2 2 2 2 2 2 2 2
    charge                (point) float64 168B 0.0 0.004017 ... 0.01115 0.01118
Attributes: (12/55)
    dataset.id:                            971cabe5-7c4c-4b71-809b-3f1c915494ea
    dataset.n_points:                      21
    schema_version:                        1
    measurement.data_origin:               raw
    measurement.id:                        8edcad19-9056-4adf-9761-e4990e6a5be6
    measurement.name:                      CyclicVoltammetry
    ...                                    ...
    params.measure_auxiliary_input:        False
    params.measure_cell_potential:         False
    params.measure_we_potential:           False
    params.enable_hardware_sync:           False
    params.enable_drop_detection:          False
    params.name:                           CyclicVoltammetry

```

A single run comes back as an [xarray.Dataset][], a measurement with repeated or stacked runs as an [xarray.DataTree][]. For more information, see [Working with Data](./data.md).

## Complete example

Below is a complete example to get started.
Make sure to update the URL and username/password.

```python
import asyncio

import pypalmsens as ps
from pypalmsens import lablink

async def main():
    method = ps.CyclicVoltammetry()

    hub = lablink.Instance('https://192.168.0.123/')
    await hub.get_info()
    session = await hub.login('test', 'test')

    instrument, *_ = await session.list_instruments()

    async with instrument.claim() as claim:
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

    Hardware sync does not work on Lablink devices yet: the hub does not act on the `EnableHardwareSync` flag that PyPalmSens sends, and `HardwareSyncAllowed` is deprecated on the API side.

On multichannel devices that support it, hardware sync can be used to [synchronize measurements between multiple channels](../measuring.md#multichannel-measurements).
When synchronization is enabled the follower device will wait until the main channel enables synchronisation.
After that, the follower and main will synchronize their measurement loop start and iterations.

Your pool of instruments must contain:

- channels from a multichannel instrument ([virtual](https://www.palmsens.com/nexus-as-a-multi-channel-instrument/) or [physical](https://www.palmsens.com/knowledgebase-article/multichannel-potentiostat/))
- the first / main channel
- at least one follower channel

To start a measurement with hardware sync:

1. Enable hardware sync on the method with [`use_hardware_sync = True`][pypalmsens.settings.General.use_hardware_sync].
2. (optional) Configure the main/follower channels with [InstrumentClaim.configure][pypalmsens.lablink.InstrumentClaim.configure] and `multichannel_role='main'` or `'follower'`, for devices that support it. Multi-instrument devices cannot be configured: channel 1 is always the main channel.
3. Start the measurement on the follower channels. The instruments are prepared and put in a waiting state.
4. Start the measurement on the main channel. This will trigger the other instruments to start as well.
