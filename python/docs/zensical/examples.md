# Examples

The following examples are also available in the [examples directory](https://github.com/palmsens/palmsens-sdk/tree/main/python/examples).

For Lablink and RackMount instruments, see the [Lablink examples](lablink/examples.md).

## Load and save data

This example loads and saves [methods][pypalmsens.load_method_file] and [measurements][pypalmsens.load_session_file], prints the curves and peaks inside a session file, and converts a measurement to a pandas DataFrame. See [Working with Files](files.md).

<!-- fmt: off -->
```python title="load_save_data.py"
--8<-- "examples/load_save_data.py"
```
<!-- fmt: on -->

[:fontawesome-solid-download: load_save_data.py](https://raw.githubusercontent.com/palmsens/palmsens-sdk/refs/heads/main/python/examples/load_save_data.py){ .md-button .md-button--primary}

[:fontawesome-solid-download:Demo CV DPV EIS IS-C electrode.pssession](https://raw.githubusercontent.com/palmsens/palmsens-sdk/refs/heads/main/python/examples/Demo CV DPV EIS IS-C electrode.pssession)
&nbsp;&nbsp;
[:fontawesome-solid-download:PSDummyCell_LSV.psmethod](https://raw.githubusercontent.com/palmsens/palmsens-sdk/refs/heads/main/python/examples/PSDummyCell_LSV.psmethod)

## Manual control

[Discover][pypalmsens.discover] a device, [connect][pypalmsens.connect] to it and control through the [instrument manager][pypalmsens.InstrumentManager]: switch the cell on, set a potential and current range, read the current, switch the cell off.

<!-- fmt: off -->
```python title="manual_control.py"
--8<-- "examples/manual_control.py"
```
<!-- fmt: on -->

[:fontawesome-solid-download: manual_control.py](https://raw.githubusercontent.com/palmsens/palmsens-sdk/refs/heads/main/python/examples/manual_control.py){ .md-button .md-button--primary}

## Manual control async

The same control sequence as above, using the [asynchronous instrument manager][pypalmsens.InstrumentManagerAsync].

<!-- fmt: off -->
```python title="manual_control_async.py"
--8<-- "examples/manual_control_async.py"
```
<!-- fmt: on -->

[:fontawesome-solid-download: manual_control_async.py](https://raw.githubusercontent.com/palmsens/palmsens-sdk/refs/heads/main/python/examples/manual_control_async.py){ .md-button .md-button--primary}

## Measure CA

A [chronoamperometry][pypalmsens.ChronoAmperometry] measurement, printing every new data point through a [callback](measuring.md#callback).

For more information, see [Methods](methods.md).

<!-- fmt: off -->
```python title="measurement_CA.py"
--8<-- "examples/measurement_CA.py"
```
<!-- fmt: on -->

[:fontawesome-solid-download: measurement_CA.py](https://raw.githubusercontent.com/palmsens/palmsens-sdk/refs/heads/main/python/examples/measurement_CA.py){ .md-button .md-button--primary}

## Measure CA async

The same [chronoamperometry][pypalmsens.ChronoAmperometry] measurement through the asynchronous instrument manager.

For more information, see [Methods](methods.md).

<!-- fmt: off -->
```python title="measurement_CA_async.py"
--8<-- "examples/measurement_CA_async.py"
```
<!-- fmt: on -->

[:fontawesome-solid-download: measurement_CA_async.py](https://raw.githubusercontent.com/palmsens/palmsens-sdk/refs/heads/main/python/examples/measurement_CA_async.py){ .md-button .md-button--primary}

## Measure CV

A [cyclic voltammetry][pypalmsens.CyclicVoltammetry] measurement over three scans, with explicit vertex potentials, scan rate and current ranges, printing every new data point through a [callback](measuring.md#callback).

For more information, see [Methods](methods.md).

<!-- fmt: off -->
```python title="measurement_CV.py"
--8<-- "examples/measurement_CV.py"
```
<!-- fmt: on -->

[:fontawesome-solid-download: measurement_CV.py](https://raw.githubusercontent.com/palmsens/palmsens-sdk/refs/heads/main/python/examples/measurement_CV.py){ .md-button .md-button--primary}

## Measure EIS

An [EIS measurement][pypalmsens.ElectrochemicalImpedanceSpectroscopy] with default settings, printing the data as it arrives through a [callback](measuring.md#callback).

For more information, see [Methods](methods.md).

<!-- fmt: off -->
```python title="measurement_EIS.py"
--8<-- "examples/measurement_EIS.py"
```
<!-- fmt: on -->

[:fontawesome-solid-download: measurement_EIS.py](https://raw.githubusercontent.com/palmsens/palmsens-sdk/refs/heads/main/python/examples/measurement_EIS.py){ .md-button .md-button--primary}

## Mixed Mode

A [Mixed Mode][pypalmsens.MixedMode] charge / discharge cycle of a lithium battery: open circuit, galvanostatic charge, potentiometric hold, open circuit, galvanostatic discharge.
The example runs a single cycle with reduced timeouts. The commented block at the top holds the parameters for a full 1000-cycle run.

<!-- fmt: off -->
```python title="mixed_mode.py"
--8<-- "examples/mixed_mode.py"
```
<!-- fmt: on -->

[:fontawesome-solid-download: mixed_mode.py](https://raw.githubusercontent.com/palmsens/palmsens-sdk/refs/heads/main/python/examples/mixed_mode.py){ .md-button .md-button--primary}

## MethodSCRIPT

A [MethodSCRIPT™](measuring.md#methodscripttm) script that reads the open circuit potential, then runs an ACV loop against it.

For more information, see [pypalmsens.MethodScript][].

<!-- fmt: off -->
```python title="measurement_MethodSCRIPT.py"
--8<-- "examples/measurement_MethodSCRIPT.py"
```
<!-- fmt: on -->

[:fontawesome-solid-download: measurement_MethodSCRIPT.py](https://raw.githubusercontent.com/palmsens/palmsens-sdk/refs/heads/main/python/examples/measurement_MethodSCRIPT.py){ .md-button .md-button--primary}

## Status callback

An [idle status][pypalmsens.data.Status] callback on the asynchronous manager. It reports current and potential while the device is idle ([idle status updates](measuring.md#idle-status-updates)) and collects the points recorded during the pretreatment phases.

<!-- fmt: off -->
```python title="measurement_status_callback.py"
--8<-- "examples/measurement_status_callback.py"
```
<!-- fmt: on -->

[:fontawesome-solid-download: measurement_status_callback.py](https://raw.githubusercontent.com/palmsens/palmsens-sdk/refs/heads/main/python/examples/measurement_status_callback.py){ .md-button .md-button--primary}

## Stream data to CSV

A [chronoamperometry][pypalmsens.ChronoAmperometry] measurement that records every new data point to a CSV file while running using a [callback][pypalmsens.data.CallbackData].

<!-- fmt: off -->
```python title="measurement_stream_to_csv.py"
--8<-- "examples/measurement_stream_to_csv.py"
```
<!-- fmt: on -->

[:fontawesome-solid-download: measurement_stream_to_csv.py](https://raw.githubusercontent.com/palmsens/palmsens-sdk/refs/heads/main/python/examples/measurement_stream_to_csv.py){ .md-button .md-button--primary}

## SWV versus OCP

A [square wave voltammetry][pypalmsens.SquareWaveVoltammetry] measurement with its begin and end potentials referenced to the measured open circuit potential ([versus OCP][pypalmsens.settings.VersusOCP]). The OCP is printed as `measurement.ocp_value` after the run.

<!-- fmt: off -->
```python title="measurement_SWV_vs_OCP.py"
--8<-- "examples/measurement_SWV_vs_OCP.py"
```
<!-- fmt: on -->

[:fontawesome-solid-download: measurement_SWV_vs_OCP.py](https://raw.githubusercontent.com/palmsens/palmsens-sdk/refs/heads/main/python/examples/measurement_SWV_vs_OCP.py){ .md-button .md-button--primary}

## Multiplexer

How to [set up and control a multiplexer][pypalmsens.settings.Multiplexer]: initialise a `mux8r2`, configure and select channels, and set up a method. The example shows an _alternating_ [CA][pypalmsens.ChronoAmperometry] measurement between channels 1 and 2, then runs a _consecutive_ [SWV][pypalmsens.SquareWaveVoltammetry] measurement on channels 1, 2, 7 and 8.

<!-- fmt: off -->
```python title="multiplexer.py"
--8<-- "examples/multiplexer.py"
```
<!-- fmt: on -->

[:fontawesome-solid-download: multiplexer.py](https://raw.githubusercontent.com/palmsens/palmsens-sdk/refs/heads/main/python/examples/multiplexer.py){ .md-button .md-button--primary}

## Abort measurement

This example aborts a running [chronoamperometry][pypalmsens.ChronoAmperometry] measurement from a callback, once the accumulated charge passes a predefined value.

This pattern is quite flexible. For the [CA][pypalmsens.ChronoAmperometry] example below, you can trigger the abort on additional data if you specify `record_auxiliary_input=True` or `record_we_potential=True` in the method. Note that in this case the callback gets called twice: once for current (y) vs time (x) and once for auxiliary (y) vs time (x). Inspect the [DataArray][pypalmsens.data.DataArray] class available via [CallbackData.y_array][pypalmsens.data.CallbackData.y_array] to distinguish the two.

See the callback classes for an overview of which data are available: [pypalmsens.data.CallbackData][] and [pypalmsens.data.CallbackDataEIS][].

<!-- fmt: off -->
```python title="measurement_abort.py"
--8<-- "examples/measurement_abort.py"
```
<!-- fmt: on -->

[:fontawesome-solid-download: measurement_abort.py](https://raw.githubusercontent.com/palmsens/palmsens-sdk/refs/heads/main/python/examples/measurement_abort.py){ .md-button .md-button--primary}


## Multichannel measurement   { #multichannel_basic }

A [chronoamperometry][pypalmsens.ChronoAmperometry] measurement on every discovered instrument in parallel using an [instrument pool](measuring.md#multichannel-measurements).
Each channel gets its own [callback](measuring.md#callback), with [functools.partial][] attaching the channel number to it.

<!-- fmt: off -->
```python title="multichannel_measurement.py"
--8<-- "examples/multichannel_measurement.py"
```
<!-- fmt: on -->

[:fontawesome-solid-download: multichannel_measurement.py](https://raw.githubusercontent.com/palmsens/palmsens-sdk/refs/heads/main/python/examples/multichannel_measurement.py){ .md-button .md-button--primary}

## Multichannel CSV writer  { #multichannel_csv_writer }

A measurement on every channel in parallel using [pypalmsens.InstrumentPoolAsync][] and `pool.submit`. Each channel writes its data to its own CSV file as the points arrive.

<!-- fmt: off -->
```python title="multichannel_csv_callback.py"
--8<-- "examples/multichannel_csv_callback.py"
```
<!-- fmt: on -->

[:fontawesome-solid-download: multichannel_csv_callback.py](https://raw.githubusercontent.com/palmsens/palmsens-sdk/refs/heads/main/python/examples/multichannel_csv_callback.py){ .md-button .md-button--primary}

## Multichannel custom loop  { #multichannel_custom_loop }

A sequence of [chronoamperometry][pypalmsens.ChronoAmperometry] measurements at increasing potentials, run on every channel in parallel using [pypalmsens.InstrumentPoolAsync][] and `pool.submit`. Each channel's measurements are saved to a `.pssession` file afterwards.

<!-- fmt: off -->
```python title="multichannel_custom_loop.py"
--8<-- "examples/multichannel_custom_loop.py"
```
<!-- fmt: on -->

[:fontawesome-solid-download: multichannel_custom_loop.py](https://raw.githubusercontent.com/palmsens/palmsens-sdk/refs/heads/main/python/examples/multichannel_custom_loop.py){ .md-button .md-button--primary}

## Multichannel HW sync  { #multichannel_hw_sync }

On multichannel devices that support it, hardware sync can be used to [synchronize measurements between multiple channels](measuring.md#multichannel-measurements).
When synchronization is enabled the follower device will wait until the main channel enables synchronisation.
After that, the follower and main will synchronize their measurement loop start and iterations.

This example connects to a [pool of instruments][pypalmsens.InstrumentPoolAsync] and runs a [chronoamperometry][pypalmsens.ChronoAmperometry] measurement on all channels simultaneously using hardware synchronization.

For hardware synchronization, you set [`use_hardware_sync = True`][pypalmsens.settings.General.use_hardware_sync] on the method.
If you use MethodSCRIPT, use `set_channel_sync 1` in your script. PyPalmSens checks for this string to check if it is necessary to set up the main/follower channels.

In addition, your pool of instruments must contain:

* channels from a single [multichannel instrument](https://www.palmsens.com/knowledgebase-article/multichannel-potentiostat/)
* the first (main) channel of the instrument
* at least one follower channel

All instruments are prepared and put in a waiting state.
The measurements are started via a hardware sync trigger on channel 1.
Only channel 1 (the main channel) has hardware required to trigger the other channels.

<!-- fmt: off -->
```python title="multichannel_HW_sync.py"
--8<-- "examples/multichannel_HW_sync.py"
```
<!-- fmt: on -->

[:fontawesome-solid-download: multichannel_HW_sync.py](https://raw.githubusercontent.com/palmsens/palmsens-sdk/refs/heads/main/python/examples/multichannel_HW_sync.py){ .md-button .md-button--primary}
