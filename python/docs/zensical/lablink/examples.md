# Examples

The following examples are also available in the [examples directory](https://github.com/palmsens/palmsens-sdk/tree/main/python/examples/lablink).

Each script is self-contained: set `URL`, `USERNAME` and `PASSWORD` at the top to your own Lablink or RackMount, then run it with `python examples/lablink/<name>.py`.

## Discover instances

[discover][pypalmsens.lablink.discover] browses the network for Lablink hubs over mDNS and returns one dictionary of properties per device. The hub has to be on the same subnet as this host; a hub in Wi-Fi hotspot mode is not advertised and must be addressed directly at `http://192.168.77.1`.

<!-- fmt: off -->
```python title="discover.py"
--8<-- "examples/lablink/discover.py"
```
<!-- fmt: on -->

[:fontawesome-solid-download: discover.py](https://raw.githubusercontent.com/palmsens/palmsens-sdk/refs/heads/main/python/examples/lablink/discover.py){ .md-button .md-button--primary}

## Connect

Create an [Instance][pypalmsens.lablink.Instance] from a known address, read its metadata from [Instance.get_info][pypalmsens.lablink.Instance.get_info], log in, and list the attached instruments. On a multichannel device every channel is an instrument of its own.

<!-- fmt: off -->
```python title="connect.py"
--8<-- "examples/lablink/connect.py"
```
<!-- fmt: on -->

[:fontawesome-solid-download: connect.py](https://raw.githubusercontent.com/palmsens/palmsens-sdk/refs/heads/main/python/examples/lablink/connect.py){ .md-button .md-button--primary}

## Measure one instrument

Claim a single instrument, run a short chronoamperometry, and fetch the stored result. The claim is released when the `async with` block ends. This is the [Lablink introduction](./index.md) as a runnable script.

<!-- fmt: off -->
```python title="measure_single.py"
--8<-- "examples/lablink/measure_single.py"
```
<!-- fmt: on -->

[:fontawesome-solid-download: measure_single.py](https://raw.githubusercontent.com/palmsens/palmsens-sdk/refs/heads/main/python/examples/lablink/measure_single.py){ .md-button .md-button--primary}

## Measure multiple instruments

Claim a list of instruments in one call and start the same method on all of them. Awaiting the jobs waits for every channel and keeps failures per instrument, so a channel that refuses the method does not abort the others. See [RackMount 16CH](./rackmount.md).

<!-- fmt: off -->
```python title="measure_multi.py"
--8<-- "examples/lablink/measure_multi.py"
```
<!-- fmt: on -->

[:fontawesome-solid-download: measure_multi.py](https://raw.githubusercontent.com/palmsens/palmsens-sdk/refs/heads/main/python/examples/lablink/measure_multi.py){ .md-button .md-button--primary}

## Pause, resume, abort

Keep the [MeasurementJob][pypalmsens.lablink.MeasurementJob] returned by `start_measurement` and interrupt the measurement with [pause][pypalmsens.lablink.MeasurementJob.pause], [resume][pypalmsens.lablink.MeasurementJob.resume] and [abort][pypalmsens.lablink.MeasurementJob.abort]. Aborting does not discard the run: the hub stores everything recorded so far, and the job's GUID still resolves to it.

<!-- fmt: off -->
```python title="control.py"
--8<-- "examples/lablink/control.py"
```
<!-- fmt: on -->

[:fontawesome-solid-download: control.py](https://raw.githubusercontent.com/palmsens/palmsens-sdk/refs/heads/main/python/examples/lablink/control.py){ .md-button .md-button--primary}

## Retrieve stored data

List the measurements stored on the hub, look one up by GUID, inspect the [xarray.Dataset][xarray.Dataset] it returns, save it as netCDF and delete it. For the dataset itself, see [Working with Datasets](./data.md).

<!-- fmt: off -->
```python title="retrieve_data.py"
--8<-- "examples/lablink/retrieve_data.py"
```
<!-- fmt: on -->

[:fontawesome-solid-download: retrieve_data.py](https://raw.githubusercontent.com/palmsens/palmsens-sdk/refs/heads/main/python/examples/lablink/retrieve_data.py){ .md-button .md-button--primary}

## Live events

This example runs a short chronoamperometry on a claimed instrument and prints every [SignalR event](events.md) the hub pushes while it runs.

<!-- fmt: off -->
```python title="signalr_events.py"
--8<-- "examples/lablink/signalr_events.py"
```
<!-- fmt: on -->

[:fontawesome-solid-download: signalr_events.py](https://raw.githubusercontent.com/palmsens/palmsens-sdk/refs/heads/main/python/examples/lablink/signalr_events.py){ .md-button .md-button--primary}
