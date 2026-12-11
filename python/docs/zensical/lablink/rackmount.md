# RackMount 16CH

The RackMount 16CH (RM16) is a 16-channel potentiostat in a 19-inch enclosure with an embedded Lablink hub. The hub runs, buffers and stores each measurement itself, so a measurement keeps going when your PC disconnects or shuts down. Every channel is either an EmStat4 LR module (ES4 version) or an EmStat Pico XR module (ESP version).

This page covers the API side. For hardware specifics (specifications, cell wiring, grounding, synchronization hardware, warm-up and maintenance) see the [RackMount 16CH operator's manual](https://www.palmsens.com/knowledgebase-article/rackmount-16ch-operators-manual/).

## Obtaining an IP

The RM16 contains an internal Lablink that is preconfigured to obtain an IP
address automatically via DHCP. It joins the network over Ethernet only.
Unlike the Lablink Hub it has no Wi-Fi and no hotspot mode, so there is no
fixed direct-connect address.

Use one of the following options to obtain the IP address for your device:

**The front display**
: The RM16 shows its IP address, alternating with its Lablink name.

**`lablink.local`**
: Open <http://lablink.local> in a browser and look up the IP of your device.

**Automatic discovery**
: Browse for `_lablink._tcp.local.` as the DNS-SD service type with [python-zeroconf](https://github.com/python-zeroconf/python-zeroconf), or let PyPalmSens do it, see below.

PyPalmSens can discover instances for you using [`lablink.discover`][pypalmsens.lablink.discover], which collects the TXT-record properties:

```pycon
>>> from pypalmsens import lablink
>>> await lablink.discover(ip_version='v4')
[{'server': 'lablink-4482605000000.local.',
  'addresses': ['192.168.0.123'],
  'name': 'RM 16CH-ES4',
  'serial': '4482605000000',
  'version': '1.2.6',
  'dedicated-version': 'Standard'},
 ...]
```

The keys come straight from the mDNS TXT record, so they don't match the
`LablinkInfo` attribute names: `serial` is the instance's `serial_number`,
`dedicated-version` is `special_version`.

Discovery is mDNS, so the device has to be on the same subnet as this host.

## Connecting

Connect to the device using the [Instance][pypalmsens.lablink.Instance] class.
Use [Instance.get_info][pypalmsens.lablink.Instance.get_info] to get device information, such as its name, model, and lablink version number.

```pycon
>>> instance = lablink.Instance('http://192.168.0.123')
>>> instance
Instance('http://192.168.0.123')
>>> await instance.get_info()
LablinkInfo(
    name='RM 16CH-ES4',
    version='1.2.6',
    special_version='Standard',
    os_version='Fedora Linux 44 (IoT Edition)',
    model='RM16E4',
    serial_number='4482605000000',
    is_measuring=False
)

```

The RM16 serial number matches the label on the rear panel, which is how you tell several devices apart. [Instance.get_info][pypalmsens.lablink.Instance.get_info] warns when the device reports a Lablink version not supported by PyPalmSens (`pypalmsens.lablink.SUPPORTED`).

## Authenticating

To start an authenticated session and get access to the entire API, use [Instance.login][pypalmsens.lablink.Instance.login]:

```pycon
>>> session = await instance.login('test', 'test')
>>> session
Session('http://192.168.0.123')

```

## Listing instruments

Internally, both in the RM16 enclosure and in the code, channels are represented by instruments.
Expect one instrument per channel, not one instrument with channels. Each channel is thus a different instrument.

You can list instruments (channels) using this command:

```pycon
>>> instruments = await session.list_instruments()
>>> instruments
[Instrument(serial_number='ES4LR24O0001'),
 Instrument(serial_number='ES4LR24O0002'),
 Instrument(serial_number='ES4LR24O0003'),
 Instrument(serial_number='ES4LR24O0004'),
 ...]

```

The module serial number uniquely identifies an instrument or channel.

The four DB25 connectors on the front each serve four channels: connector 1 covers channels 1-4, connector 2 covers 5-8, and so on. [Instrument.get_info][pypalmsens.lablink.Instrument.get_info] carries the hub's own grouping fields: `MultiChannelId`, `MultiChannelIndex`, `BelongsToMultiChannelInstrument`. This way, you can map a serial back to a channel number on a connector.

## Measuring

There are two ways to run a measurement: on a single channel through [Instrument][pypalmsens.lablink.Instrument], or on several at once through [Session][pypalmsens.lablink.Session].

To start a measurement, first claim a channel or list of channels. A claim reserves the channel for your session. It is released when the block exits, even on error.

### Single channel

To run on a single channel:

```pycon
>>> import pypalmsens as ps
>>> method = ps.ChronoAmperometry(run_time=10)  # s

>>> instrument, *_ = instruments

>>> async with instrument.claim() as claim:
...     job = await claim.start_measurement(method=method)
...     measurement = await job

>>> measurement
Measurement(guid='69b1e9d4-ebdb-4100-8be9-0f3d62ae1cc6')

```

The measurement is a reference to the raw data in the hub's measurement database.
Retrieve the data using [Measurement.get_data][pypalmsens.lablink.Measurement.get_data].

```pycon
>>> dataset = await measurement.get_data()
>>> dataset
<xarray.Dataset> Size: 5kB
...

```

### Multiple channels

To run on multiple channels:

```pycon
>>> async with session.claim(instruments) as claims:
...     jobs = await claims.start_measurement(method=method)
...     measurements = await jobs

>>> measurements
[Measurement(guid='936f2955-7c78-460f-8465-5a0eb52c1e23'),
 Measurement(guid='dfbd74ad-5e38-489d-9f39-7d54b0ef494b'),
 Measurement(guid='5b84c660-0e68-4825-81f1-51de06757bb1'),
 Measurement(guid='2792d5b0-8a62-49e5-81de-c7b99df60dd4'),
 ...]

```

Here, `measurements` is a list of references in the RM16 database.
Retrieve the data using [Session.get_measurements_data][pypalmsens.lablink.Session.get_measurements_data].

```pycon
>>> data = await session.get_measurements_data(measurements)
>>> data
[<xarray.Dataset> Size: 5kB,
 <xarray.Dataset> Size: 5kB,
 <xarray.Dataset> Size: 5kB,
 <xarray.Dataset> Size: 5kB,
 ...]
```

`await jobs` waits for every channel and returns one entry per instrument: a `Measurement` on success, the exception on failure. A channel that refuses the method therefore does not abort the others, so check for exceptions before fetching data.

## Hardware synchronization

!!! warning "Partial support"

    Channel roles can be configured, but the hub ignores the `EnableHardwareSync` flag that PyPalmSens sends, so the stack will not start simultaneously. See [support status](./status.md).

The RM16 synchronizes its channels in hardware, which is what lets several working electrodes share one cell in a polypotentiostat setup. The wiring side is independent of the software status above: several RM16 devices can be daisy-chained with the supplied link cables, from `Out` of one device to `In` of the next. The rear sync switch of exactly one device in the stack should be set to `Master` and all others to `Slave`. The main channel is the first channel of the device set to `Master`.

1. Enable hardware sync on the method with [`use_hardware_sync = True`][pypalmsens.settings.General.use_hardware_sync].
2. Assign roles with [InstrumentClaim.configure][pypalmsens.lablink.InstrumentClaim.configure] using `multichannel_role='main'` or `'follower'`.
3. Start the followers first so they wait, then start the main channel to trigger the rest of the stack. See [hardware sync](./index.md#hardware-sync).
