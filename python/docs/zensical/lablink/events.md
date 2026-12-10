# Event management

While a measurement runs, a Lablink server pushes events to its clients over a
[SignalR](https://learn.microsoft.com/aspnet/core/signalr/introduction) hub.
These events tell you when a measurement starts and stops, what the instrument is doing, and when new data points arrive.

PyPalmSens does not come with a SignalR client.
You can talk to the hub with any SignalR library.

The examples on this page use [`signalrcore`](https://pypi.org/project/signalrcore/), which has both a sync and an async API:

```bash
pip install signalrcore websockets
```

`websockets` is an optional dependency for push events. Without it the async client falls back to long polling, which is slower and produces more requests.

## SignalR hub

Every Lablink instance exposes a single hub at `/hub`.

A plain `/hub` connection receives lablink-wide events, see below.
Use [Session.get_signalr_url][pypalmsens.lablink.Session.get_signalr_url] to build that URL from your session.

```pycon
>>> session.get_signalr_url()
'http://127.0.0.1:5000/hub'
```

Instrument-specific events can be registered on `/hub?instrumentId=<serial>`, where `<serial>` is the serial number for your channel or instrument.
Use [Instrument.get_signalr_url][pypalmsens.lablink.Instrument.get_signalr_url] for the instrument url:

```pycon
>>> instrument.get_signalr_url()
'http://127.0.0.1:5000/hub?instrumentId=ES4LR20B0008'
```

Open additional connections to receive events from multiple instruments.

## Connecting and registering callbacks

The hub needs the same credentials as the REST API, so pass the bearer token of your
[Session][pypalmsens.lablink.Session] as an `Authorization` header. The token is only checked
when the connection opens, so a long-running connection keeps working after the token expires. Register handlers before calling `start()`:

```python
import asyncio

from pypalmsens import lablink
from signalrcore.aio.aio_hub_connection_builder import AIOHubConnectionBuilder


async def on_data(args):
    scan_index, point_index, values = args
    print(f'scan {scan_index}, point {point_index}: {values}')


async def on_finished(args):
    print('measurement finished')


async def main():
    instance = lablink.Instance('http://127.0.0.1:5000')
    session = await instance.login('test', 'test')
    instrument, *_ = await session.list_instruments()

    headers = {'Authorization': f'Bearer {session.token}'}
    hub = (
        AIOHubConnectionBuilder()
        .with_url(instrument.get_signalr_url(), options={'headers': headers})
        .build()
    )

    hub.on('ReceiveData', on_data)
    hub.on('ReceiveMeasurementFinished', on_finished)

    await hub.start()
    ...
    await hub.stop()


asyncio.run(main())
```

Handler arguments arrive as a plain [list][], in the order given in the tables below.
Both plain functions and coroutine functions are accepted.
A handler that raises is logged by SignalR and does not break the connection.
An event nobody subscribes to is simply dropped.

SignalR reconnects automatically after a disconnect: handlers registered with `hub.on()` stay
registered, but events sent while disconnected are lost.

For synchronous code, use [`HubConnectionBuilder`](https://pypi.org/project/signalrcore/) instead of `AIOHubConnectionBuilder`. The rest of the examples here are unchanged.

See [`examples/lablink/signalr_events.py`](https://github.com/PalmSens/PyPalmSensSDK/blob/main/examples/lablink/signalr_events.py) for an example script that prints every event of a short chronoamperometry run.

## Instrument events

These arrive on a connection that includes `?instrumentId=<serial>`.

### Measurement lifecycle

| Event | Triggered when... | Arguments |
| :--- | :--- | :--- |
| `ReceiveMeasurementStarted` | A measurement starts | none |
| `ReceiveMeasurementFinished` | A measurement ends normally | none |
| `ReceiveMeasurementAborted` | A measurement is aborted | none |
| `ReceiveMeasurementPaused` | The measurement is paused or resumed | `is_paused` (bool) |
| `ReceiveMeasurementStage` | The measurement moves to another stage | `stage` ([MeasurementStage](#measurementstage)) |
| `ReceiveOCPDetermined` | An open-circuit potential is determined | `ocp` (float, volts) |


!!! note "Finished or aborted"

    A measurement ends with either `ReceiveMeasurementFinished` or
    `ReceiveMeasurementAborted`, never both.

### Data

| Event | Triggered when... | Arguments |
| :--- | :--- | :--- |
| `ReceiveDataSetStarted` | A new dataset (scan) begins | `scan_index` (int), `layout` (object, see below) |
| `ReceiveDataSetFinished` | A dataset completes | `scan_index` (int) |
| `ReceiveData` | A data point is recorded | `scan_index` (int), `point_index` (int), `values` (list) |

Most methods produce a single dataset. Only cyclic voltammetry currently emits
more than one (with repeated scans enabled).

The `layout` argument of `ReceiveDataSetStarted` is `{"dataValueTypes": [...]}`:
the column names of the dataset in the order they appear.
The `values` list of `ReceiveData` follows that order, so combining the two handlers
decodes each point into a dict keyed by column name:

```python
columns = []

async def on_dataset_started(args):
    scan_index, layout = args
    columns.extend(layout['dataValueTypes'])

async def on_data(args):
    scan_index, point_index, values = args
    point = dict(zip(columns, values))
    print(point['AppliedPotential'], point['MeasuredCurrent'])

hub.on('ReceiveDataSetStarted', on_dataset_started)
hub.on('ReceiveData', on_data)
```

The names match the columns of the [xarray.Dataset][] returned by [get_data][pypalmsens.lablink.Measurement.get_data].
For example, a voltammetry run typically starts with `['Timestamp', 'TimingStatus', 'AppliedPotential', 'MeasuredCurrent', 'CurrentRange', 'CurrentReadingStatus', 'Charge']`.

Timestamps are .NET `TimeSpan` strings such as `'00:00:01.4500000'`, counted from the start of the measurement.

`ReceiveData` reports exactly the same numbers as in [get_data][pypalmsens.lablink.Measurement.get_data], so it is a reliable way to follow a measurement live.

### Notifications

| Event | Triggered when... | Arguments |
| :--- | :--- | :--- |
| `ReceiveNotification` | The instrument reports a message or runtime error | `level` ([NotificationLevel](#notificationlevel)), `message` (str), optional `exception` (or `None`) |

### Workflow lifecycle

Workflows are user-defined scripts that run several commands in a row.

!!! note "Deferred"

    Workflow support is still pending ([#549](https://github.com/PalmSens/palmsens-sdk/issues/549)).
    These events and their signatures may still change.

| Event | Triggered when... | Arguments |
| :--- | :--- | :--- |
| `ReceiveWorkflowStarted` | A workflow starts | none |
| `ReceiveWorkflowFinished` | A workflow finishes | none |
| `ReceiveWorkflowCommandStarted` | A workflow command starts | `script_path` (str), `workflow_command_id` (str) |
| `ReceiveWorkflowCommandFinished` | A workflow command finishes | `script_path` (str), `workflow_command_id` (str) |

## Lablink-wide events

These arrive on a plain `/hub` connection, without `?instrumentId=`.

| Event | Triggered when... | Arguments |
| :--- | :--- | :--- |
| `ReceiveInstrumentAdded` | An instrument is attached | none |
| `ReceiveInstrumentRemoved` | An instrument is detached | none |
| `ReceiveMeasurementStarted` | A measurement starts on any instrument | `instrument_serial` (str) |
| `ReceiveMeasurementFinished` | A measurement ends on any instrument | `instrument_serial` (str) |
| `ReceiveNotification` | The server reports a message | `level` ([NotificationLevel](#notificationlevel)), `message` (str), optional `exception` (or `None`) |

!!! warning "Same name, different arguments"

    `ReceiveMeasurementStarted`, `ReceiveMeasurementFinished`, and `ReceiveNotification`
    exist on both connections: on the instrument connection they carry no serial
    number, on the general connection they do.

## Values

The integer arguments map onto enums on the server. PyPalmSens exposes them so handlers can decode arguments without magic numbers:

- [MeasurementStage][pypalmsens.lablink.MeasurementStage]
- [ReadingStatus][pypalmsens.lablink.ReadingStatus]
- [TimingStatus][pypalmsens.lablink.TimingStatus]
- [NotificationLevel][pypalmsens.lablink.NotificationLevel]

### MeasurementStage

| Value | Meaning |
| :--- | :--- |
| 0 | Idle |
| 1 | Conditioning |
| 2 | Deposition |
| 3 | Versus OCP |
| 4 | Equilibration |
| 5 | Measurement |
| 6 | Drop detection |
| 7 | iR compensation determination |

Usage example:

```python
from pypalmsens.lablink import MeasurementStage

async def on_stage(args):
    if MeasurementStage(args[0]) is MeasurementStage.VersusOCP:
        ...
```

### ReadingStatus

| Value | Meaning |
| :--- | :--- |
| -1 | Unknown |
| 0 | OK |
| 1 | Overload |
| 2 | Underload |
| 3 | Overload warning |

### TimingStatus

| Value | Meaning |
| :--- | :--- |
| -1 | Unknown |
| 0 | OK |
| 1 | Over step |

Usage example:

```python
from pypalmsens.lablink import ReadingStatus

status = ReadingStatus(point['CurrentReadingStatus'])  # e.g. ReadingStatus.OK
```

### NotificationLevel

| Value | Meaning |
| :--- | :--- |
| 0 | Trace |
| 1 | Debug |
| 2 | Information |
| 3 | Warning |
| 4 | Error |
| 5 | Critical |
| 6 | None |

Usage example:

```python
from pypalmsens.lablink import NotificationLevel

async def on_notification(args):
    level, message, exception = args
    if level >= NotificationLevel.Warning:
        print(f'{NotificationLevel(level).name}: {message}')
```
