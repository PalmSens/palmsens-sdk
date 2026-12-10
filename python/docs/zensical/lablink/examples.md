# Examples

The following examples are also available in the [examples directory](https://github.com/palmsens/palmsens-sdk/tree/main/python/examples/lablink).

## Live events

This example runs a short chronoamperometry on a claimed instrument and prints every [SignalR event](events.md) the hub pushes while it runs. Set `LABLINK_URL` to your Lablink or RackMount server before running.

<!-- fmt: off -->
```python title="signalr_events.py"
--8<-- "examples/lablink/signalr_events.py"
```
<!-- fmt: on -->

[:fontawesome-solid-download: signalr_events.py](https://raw.githubusercontent.com/palmsens/palmsens-sdk/refs/heads/main/python/examples/lablink/signalr_events.py){ .md-button .md-button--primary}
