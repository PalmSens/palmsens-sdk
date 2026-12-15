# Changelog

<!-- Latest-->
## PyPalmSens 2.4.0

> :fontawesome-brands-github: <a href="https://github.com/palmsens/palmsens-sdk/releases/tag/python-2.4.0">python-2.4.0</a>
| :fontawesome-brands-python: <a href="https://pypi.org/project/pypalmsens/2.4.0">pypalmsens-2.4.0</a>
| :fontawesome-solid-calendar: 2026-12-15

This release adds support for Lablink, offline checks for device method support, and revised multiplexer channel numbering.

### Lablink Hub and Rackmount 16CH support

PyPalmSens now supports the [Lablink Hub](https://www.palmsens.com/product/lablink-hub/) and [Rackmount 16CH](https://www.palmsens.com/product/rackmount-16ch/). Use the `pypalmsens.lablink` module to connect to your Lablink instance, manage instruments and channels, start measurements, and dowload data.

```python
import pypalmsens as ps
from pypalmsens import lablink

hub = lablink.Instance('https://192.168.0.123/')
session = await hub.login('Alice', 'hunter2')

method = ps.ChronoAmperometry(run_time=10)  # s

instrument, *_ = instruments

async with instrument.claim() as claim:
    job = await claim.start_measurement(method=method)
    measurement = await job

data = await measurement.get_data()
```

See [the Lablink documentation section](https://dev.palmsens.com/python/latest/_attachments/lablink/) for more information.

Lablink is under active development. Although the Python API should mostly hold up, method names and signatures may change in future versions. Keep an eye on the changelog and [support status page](https://dev.palmsens.com/python/latest/_attachments/lablink/status/).

### Offline capabilities support

This release adds and offline check for device support in methods.
Use method.capability_errors() to show a list of potential issues,
and method.supports() to return True/False depending on whether a method is supported:

```pycon
>>> method = ps.CyclicVoltammetry()
>>> method.current_range.min = '100pA'
>>> method.capability_errors('emstat4hr')
["Unsupported current range value: min='100pA'"]
>>> method.supports('emstat4hr')
False
>>> method.supports('palmsens4')
True
```

### Consistent 1-based multiplexer channel numbers

Multiplexer channel numbers are now 1-based throughout the Python API, matching
the numbers on the multiplexer and in PSTrace. The instrument's 0-based indices
stay internal and no longer surface.

Before:

```python
manager.set_multiplexer_channel(0)     # selects channel 1
curve.mux_channel                      # 0 for channel 1, -1 when unused
```

After:

```python
manager.select_multiplexer_channel(1)  # errors when out of range
curve.mux_channel                      # 1 for channel 1, None when unused
```

`settings.Multiplexer.channels` now validates the channel number: values outside 1-128 raise a
`ValidationError` instead of a .NET index error.

The documentation better explains the behaviour and is now consistent with the API.

### What's changed

- Consistent 1-based multiplexer channel numbers ([#564](https://github.com/palmsens/palmsens-sdk/pull/564))
- Add offline capabilities + supported ranges check ([#533](https://github.com/palmsens/palmsens-sdk/pull/533))
- Fix `is_measuring` always returning False ([#544](https://github.com/palmsens/palmsens-sdk/pull/544))
- Fix hw sync for CA ([#555](https://github.com/palmsens/palmsens-sdk/pull/555))
- Refactor test suite into offline / instrument / lablink suites ([#546](https://github.com/palmsens/palmsens-sdk/pull/546))

#### Lablink integration

- Add Lablink support ([#558](https://github.com/palmsens/palmsens-sdk/pull/558), [#563](https://github.com/palmsens/palmsens-sdk/pull/563), [#566](https://github.com/palmsens/palmsens-sdk/pull/566), [#570](https://github.com/palmsens/palmsens-sdk/pull/570), [#574](https://github.com/palmsens/palmsens-sdk/pull/574))
- Implement pure-Python method mapper to avoid DDL dependency ([#531](https://github.com/palmsens/palmsens-sdk/pull/531), [#556](https://github.com/palmsens/palmsens-sdk/pull/556))
- Update user API and fix issues found while testing Lablink ([#569](https://github.com/palmsens/palmsens-sdk/pull/569), [#568](https://github.com/palmsens/palmsens-sdk/pull/568))
- Document supported Lablink SignalR events and update Lablink documentation ([#571](https://github.com/palmsens/palmsens-sdk/pull/571), [#573](https://github.com/palmsens/palmsens-sdk/pull/573))
- Tests and maintenance: refactor, fix broken tests, and improve regression coverage ([#534](https://github.com/palmsens/palmsens-sdk/pull/534), [#548](https://github.com/palmsens/palmsens-sdk/pull/548), [#572](https://github.com/palmsens/palmsens-sdk/pull/572))
- Track Lablink API endpoint implementation status in a status table ([#545](https://github.com/palmsens/palmsens-sdk/pull/545), [#547](https://github.com/palmsens/palmsens-sdk/pull/547), [#577](https://github.com/palmsens/palmsens-sdk/pull/577))

## PyPalmSens 2.3.0

> :fontawesome-brands-github: <a href="https://github.com/palmsens/palmsens-sdk/releases/tag/python-2.3.0">python-2.3.0</a>
| :fontawesome-brands-python: <a href="https://pypi.org/project/pypalmsens/2.3.0">pypalmsens-2.3.0</a>
| :fontawesome-solid-calendar: 2026-11-06

Next to substantial documentation updates and several small bug fixes, notable features for this release include:

### Support for Python 3.15

This release of PyPalmSens is tested and working on Python 3.15. Note that PyYAML does not yet ship wheels for 3.15, so installs may fail. See [this PyYAML issue](https://github.com/yaml/pyyaml/issues/951) for work-arounds until upstream releases them.

### Simulating impedance spectra

This release adds `CircuitModel.simulate()` to simulate a circuit's impedance spectrum (Ω) from a CDC with known parameters. See [the documentation](https://dev.palmsens.com/python/latest/_attachments/circuit_fitting/#simulating-impedance) for more information.

```python
>>> import pypalmsens as ps
>>> cdc = 'R(RC)'
>>> parameters = [560, 10_000, 33e-9]

>>> model = ps.fitting.CircuitModel(cdc=cdc)
>>> result = model.simulate(parameters=parameters)

>>> result.z_imag
array([ -207.25601164,  -250.06598938,  -301.69164849, ...]
>>> result.z_real
array([10555.70264784, 10553.74278482, 10550.88991556, ...]
>>> result.z_phase
array([ -1.12482982,  -1.35734266,  -1.63786653, ...]

>>> fig = result.plot_nyquist()
>>> fig = result.plot_bode()
```

### Manually setting current ranges and modes

With this release you can manually set the current and change modes. To set the current:

```python
import pypalmsens as ps

manager = ps.connect()
manager.set_current(0.1)
```

Setting the current or potential will automatically switch the active measurement mode to 'galvanostatic' or 'potentiostatic', respectively.

Retrieve the mode using `get_mode`:

```python
manager.get_mode()
# 'galvanostatic'
```

You can switch modes using `set_mode`:

```python
manager.set_mode('potentiostatic')
# or
manager.set_mode('galvanostatic')
```

### What's changed

- Add settable titles for `Measurement` ([#510](https://github.com/palmsens/palmsens-sdk/pull/510))
- Add set_current / get_mode / set_mode to InstrumentManager ([#513](https://github.com/palmsens/palmsens-sdk/pull/513))
- Fix geis callback ([#515](https://github.com/palmsens/palmsens-sdk/pull/515))
- Update documentation ([#509](https://github.com/palmsens/palmsens-sdk/pull/509), [#517](https://github.com/palmsens/palmsens-sdk/pull/517), [#518](https://github.com/palmsens/palmsens-sdk/pull/518), [#520](https://github.com/palmsens/palmsens-sdk/pull/520), [#527](https://github.com/palmsens/palmsens-sdk/pull/527))
- Fix memory leak ([#519](https://github.com/palmsens/palmsens-sdk/pull/519))
- Small fixes for PyPalmSens (webinar) ([#521](https://github.com/palmsens/palmsens-sdk/pull/521))
- Include support for python 3.15 ([#507](https://github.com/palmsens/palmsens-sdk/pull/507))
- Add function to simulate impedance to circuit fit model ([#528](https://github.com/palmsens/palmsens-sdk/pull/528))
- Add BipotCR and BipotReadingStatus to dict export ([#524](https://github.com/palmsens/palmsens-sdk/pull/524))


## PyPalmSens 2.2.0

> :fontawesome-brands-github: <a href="https://github.com/palmsens/palmsens-sdk/releases/tag/python-2.2.0">python-2.2.0</a>
| :fontawesome-brands-python: <a href="https://pypi.org/project/pypalmsens/2.2.0">pypalmsens-2.2.0</a>
| :fontawesome-solid-calendar: 2026-10-09

This release adds methods for array and curve manipulation.

### DataArray manipulation

The `DataArray` wrapper now supports in-place mutation via Python slice assignment, so you can overwrite values without creating a new array. Assign a sequence to a slice to replace that range. You can also assign a scalar to broadcast it across the slice.

Alternatively, use [DataArray.update][pypalmsens.data.DataArray.update] to replace all values at once. Both methods raise `ValueError` if the supplied data length does not match the DataArray.

```python
>>> import pypalmsens as ps
>>> arr = ps.data.DataArray([0, 0, 0, 0])

# Replace the whole array in-place
>>> arr[:] = [1, 2, 3, 4]
>>> arr
[1.0, 2.0, 3.0, 4.0]

# Broadcast a scalar into a sub-range
>>> arr[1:3] = 99
>>> arr
[1.0, 99.0, 99.0, 4.0]

# Replace all values
>>> arr.update([5, 6, 7, 8])
>>> arr
[5.0, 6.0, 7.0, 8.0]
```

Note if you got the data from a DataSet or Curve, the changes will propegate to the parent class as well.

### DataArray arithmetic operations

- `curve_a + curve_b` and `curve_a - curve_b` now return new `Curve` objects
- `array_a + array_b` and `array_a - array_b` now return new `DataArray` objects.
- `array * value` now multiplies by that scalar value and returns new `DataArray` objects.

### New methods

- [DataArray.normalize][pypalmsens.data.DataArray.normalize]: return a new `DataArray` with values scaled to the `0–1` range.
- [Curve.concat][pypalmsens.data.Curve.concat]: append another curve's x/y `DataArray` values onto this curve and returns a new `Curve`.

### Exceptions submodule

PyPalmSens specific exceptions can now be accessed via [pypalmsens.exceptions][] submodule.

### What's changed

- Add curve/array arithmetic operators (`+`, `-`, `*`) ([#483](https://github.com/palmsens/palmsens-sdk/pull/483))
- Add `DataArray.normalize` and `Curve.concat` methods ([#484](https://github.com/palmsens/palmsens-sdk/pull/484))
- Add constructors for `DataArray`, `Curve`, `DataSet` and `Measurement` objects ([#485](https://github.com/palmsens/palmsens-sdk/pull/485), [#486](https://github.com/palmsens/palmsens-sdk/pull/486), [#489](https://github.com/palmsens/palmsens-sdk/pull/489), [#490](https://github.com/palmsens/palmsens-sdk/pull/490))
- Add array value replace function ([#488](https://github.com/palmsens/palmsens-sdk/pull/488))
- Expose exceptions to public api ([#491](https://github.com/palmsens/palmsens-sdk/pull/491))
- Wrap C# Tasks to asyncio futures ([#494](https://github.com/palmsens/palmsens-sdk/pull/494), [#495](https://github.com/palmsens/palmsens-sdk/pull/495))
- Add note for fedora users for ftdi ([#498](https://github.com/palmsens/palmsens-sdk/pull/498))
- Fix trigger flags always enabled on export ([#500](https://github.com/palmsens/palmsens-sdk/pull/500), [#501](https://github.com/palmsens/palmsens-sdk/pull/501))
- Fix peak repr ([#502](https://github.com/palmsens/palmsens-sdk/pull/502))
- Add examples to method and settings docstrings ([#504](https://github.com/palmsens/palmsens-sdk/pull/504), [#506](https://github.com/palmsens/palmsens-sdk/pull/506))


## PyPalmSens 2.1.0

> :fontawesome-brands-github: <a href="https://github.com/palmsens/palmsens-sdk/releases/tag/python-2.1.0">python-2.1.0</a>
| :fontawesome-brands-python: <a href="https://pypi.org/project/pypalmsens/2.1.0">pypalmsens-2.1.0</a>
| :fontawesome-solid-calendar: 2026-09-08

This is a minor release that adds baseline correction for curves.

### Baseline correction

This method calculates and applies a baseline correction using a specified
moving average window size and a maximum number of sweeps allowed.

The function returns a named tuple, so you can unpack the two values directly as a tuple:

```pycon
>>> corrected, baseline = curve.remove_baseline(max_sweeps=500, window_size=2)
```

Or access them by name:

```pycon
>>> result = curve.remove_baseline(max_sweeps=500, window_size=2)
>>> result.corrected, result.baseline
```

See the [baseline correction](../data#baseline-correction) documentation to learn more.

### What's changed

- Add method for baseline correction ([#481](https://github.com/palmsens/palmsens-sdk/pull/481))

## PyPalmSens 2.0.0

> :fontawesome-brands-github: <a href="https://github.com/palmsens/palmsens-sdk/releases/tag/python-2.0.0">python-2.0.0</a>
| :fontawesome-brands-python: <a href="https://pypi.org/project/pypalmsens/2.0.0">pypalmsens-2.0.0</a>
| :fontawesome-solid-calendar: 2026-09-07

PyPalmSens 2.0.0 is a major release that updates the PalmSens core libraries to .NET 10, streamlines several APIs for better readability, and adds support for digital GPIO.

!!! Note "Breaking changes"

    This release includes several breaking changes. System requirements have changed, and some functions were renamed or moved to improve clarity. Please see the changes below to make sure your code continues to work.

### .NET 10

All versions of PyPalmSens now depend on the **.NET 10 (LTS)** runtime. This unifies the build system across the library, making the code easier to update in the long term.

| Platform | Dropped Support | Required Runtime | Action |
| :--- | :--- | :--- | :--- |
| Windows | .NET Framework 4.7.2 | .NET 10 (LTS) | Upgrade to .NET 10. |
| Linux / Mac | .NET 9 | .NET 10 (LTS) | Upgrade to .NET 10. |

Please make sure your environment is updated to .NET 10 before upgrading PyPalmSens.

You can check which runtimes you have installed by running: `dotnet --list-runtimes`.

See the updated [installation instructions]() to learn more.

### Dropped support for Python 3.10

Since Python 3.10 will no longer receive security updates after October, this release officially drops support for it. PyPalmSens now requires **Python 3.11 or higher**.

### Digital GPIO

You can now control the instrument's digital pins directly via the `pypalmsens.GPIO` and `pypalmsens.GPIOAsync` classes. This allows you to read logic levels, drive outputs, or toggle control lines for external hardware.

The GPIO API is available through the `InstrumentManager.gpio` and `InstrumentManagerAsync.gpio` attributes, making it simple to read and write pin states:

```python
>>> manager = ps.connect()

# Reading a pin
>>> manager.gpio.read(0)
'low'

# Writing to a pin
>>> manager.gpio.write(0, 'high')
>>> manager.gpio.write(0, 'low')
>>> manager.gpio.write(0, 'toggle')
```

Learn more: [GPIO Documentation](https://dev.palmsens.com/python/latest/_attachments/gpio/)

### Deprecated functions

This release removes several old function paths and class names that were previously marked as deprecated.

Need to update your code? See the table below for renamed functions and their replacements.

| Deprecated Function/Path | New Function/Path |
| :--- | :--- |
| `pypalmsens.data.Dataset.arrays_by_name` | `pypalmsens.data.Dataset.arrays(name=...)` |
| `pypalmsens.data.Dataset.arrays_by_quantity` | `pypalmsens.data.Dataset.arrays(quantity=...)` |
| `pypalmsens.data.Dataset.arrays_by_type` | `pypalmsens.data.Dataset.arrays(type=...)` |
| `pypalmsens.mixed_mode.MixedMode` | `pypalmsens.MixedMode` |
| `pypalmsens.mixed_mode.ConstantE` | `pypalmsens.stages.ConstantE` |
| `pypalmsens.mixed_mode.ConstantI` | `pypalmsens.stages.ConstantI` |
| `pypalmsens.mixed_mode.Impedance` | `pypalmsens.stages.Impedance` |
| `pypalmsens.mixed_mode.OpenCircuit` | `pypalmsens.stages.OpenCircuit` |
| `pypalmsens.mixed_mode.SweepE` | `pypalmsens.stages.SweepE` |
| `pypalmsens.settings.AllowedCurrentRanges` | `pypalmsens.types.AllowedCurrentRanges` |
| `pypalmsens.settings.AllowedDeviceState` | `pypalmsens.types.AllowedDeviceState` |
| `pypalmsens.settings.AllowedMethods` | `pypalmsens.types.AllowedMethods` |
| `pypalmsens.settings.AllowedPotentialRanges` | `pypalmsens.types.AllowedPotentialRanges` |
| `pypalmsens.settings.AllowedReadingStatus` | `pypalmsens.types.AllowedReadingStatus` |
| `pypalmsens.settings.AllowedTimingStatus` | `pypalmsens.types.AllowedTimingStatus` |

### Updated *versus OCP* API

We updated how to define "versus OCP" settings. In 1.x, these were configured using a bitmask via the `mode` parameter. This was often confusing for techniques like EIS, AD, and LSV.

The new syntax uses *keywords* instead of bitmasks. This change also makes it clear which methods support OCP and which specific potentials can be defined against it.

- Old Syntax: `VersusOCP(mode=3, max_ocp_time=10)`
- New Syntax: `VersusOCP(potentials=['vertex1', 'vertex2'], timeout=10)`

Fox example, CV with vertex 1 and 2 defined against OCP:

```python
>>> import pypalmsens as ps
>>> method = ps.CyclicVoltammetry(
...     versus_ocp={
...         'potentials': ['vertex1', 'vertex2'],
...         'timeout': 10,  # s
...     }
... )
>>> ps.measure(method, callback=print)
```

Learn more: [VersusOCP class](https://dev.palmsens.com/python/latest/_attachments/reference/methods/settings/#pypalmsens.settings.VersusOCP).

### Updated Multiplexer API

This release cleans up the multiplexer settings to make them easier to use and less error-prone.

**1. Model names instead of integers**

`initialize_multiplexer` now takes a model name instead of an integer:

```python
# Before
manager.initialize_multiplexer(2)

# After
manager.initialize_multiplexer('mux8r2') # Valid values: 'mux8', 'mux16', 'mux8r2'
```

**2. Renamed Configuration Methods**

`set_mux8r2_settings()` has been renamed to `configure_mux8r2()` for better clarity:

- Before: `InstrumentManager(Async).set_mux8r2_settings()`
- After: `InstrumentManager(Async).configure_mux8r2()`

**3. Parameter and field renames**

The keyword arguments for `configure_mux8r2` and fields for `settings.Multiplexer` are now _keyword-only_. We also shortened several long names and changed `unused_we` from an integer to a string (e.g., use `'float'`, `'ground'`, or `'standby'`).

| Before (1.x) | After (2.x) |
| :--- | :--- |
| `connect_sense_to_working_electrode` | `connect_se_we` |
| `combine_reference_and_counter_electrodes` | `combine_re_ce` |
| `use_channel_1_reference_and_counter_electrodes` | `common_re_ce` |
| `set_unselected_channel_working_electrode` (int) | `unused_we` (`'float'`, `'ground'`, `'standby'`) |

For example, configuring a multiplexer for a CA experiment:

```python
ps.ChronoAmperometry(
    multiplexer={
        'mode': 'alternate',
        'channels': [1, 2],
        'connect_se_we': False,
        'combine_re_ce': False,
        'common_re_ce': False,
        'unused_we': 'float',
    },
)
```

### What's changed

- Move to .NET 10 for PyPalmSens on Windows ([#447](https://github.com/palmsens/palmsens-sdk/pull/447), [#472](https://github.com/palmsens/palmsens-sdk/pull/472))
- Remove deprecated functions ([#455](https://github.com/palmsens/palmsens-sdk/pull/455))
- Refactor setting vs OCP parameters ([#456](https://github.com/palmsens/palmsens-sdk/pull/456))
- Remove BipotCurrentRange class and re-use CurrentRange ([#457](https://github.com/palmsens/palmsens-sdk/pull/457))
- Update PalmSens-stubs for type checking ([#459](https://github.com/palmsens/palmsens-sdk/pull/459))
- Improvements to circuit fitting ([#460](https://github.com/palmsens/palmsens-sdk/pull/460), [#461](https://github.com/palmsens/palmsens-sdk/pull/461), [#462](https://github.com/palmsens/palmsens-sdk/pull/462), [#463](https://github.com/palmsens/palmsens-sdk/pull/463))
- Streamline multiplexer API with model literals and shorter names ([#467](https://github.com/palmsens/palmsens-sdk/pull/467))
- Several small fixes ([#468](https://github.com/palmsens/palmsens-sdk/pull/468))
- Implement read/write digital pins ([#469](https://github.com/palmsens/palmsens-sdk/pull/469), [#470](https://github.com/palmsens/palmsens-sdk/pull/470))
- Add version tag to MethodScript ([#471](https://github.com/palmsens/palmsens-sdk/pull/471))
- Drop support for Python 3.10 ([#474](https://github.com/palmsens/palmsens-sdk/pull/474))

## PyPalmSens 1.11.0

> :fontawesome-brands-github: <a href="https://github.com/palmsens/palmsens-sdk/releases/tag/python-1.11.0">python-1.11.0</a>
| :fontawesome-brands-python: <a href="https://pypi.org/project/pypalmsens/1.11.0">pypalmsens-1.11.0</a>
| :fontawesome-solid-calendar: 2026-08-14

This is a fairly large release that adds better support for interacting with low level device features. 1.11 adds support for communicating querying the device via the communications protocol and manipulating the internal storage of the device.

Event handling was also significantly expanded. You can now set callbacks to the many hooks available on the measurement loop.

Finally, this release brings new functions for saving/loading data, as well as many small bug fixes and improvements.

### Event handling

This release greatly improves support for event handling. These can be used, for example, to update plots, stream data to a file, or manage progress updates. You can attach callbacks to many measurement hooks:

 - `'curve_begin'`
 - `'curve_end'`
 - `'curve_new_data'`
 - `'eis_data_begin'`
 - `'eis_data_end'`
 - `'eis_new_data'`
 - `'measurement_begin'`
 - `'measurement_end'`
 - `'measurement_setup'`
 - `'measurement_teardown'`
 - `'receive_message'`
 - `'receive_status'`
 - `'error'`

 All of these can be accessed via [`InstrumentManager.on()`][pypalmsens.InstrumentManager.on] or convenience functions such as [`InstrumentManager.on_new_data`][pypalmsens.InstrumentManager.on_curve_new_data]. For example:

```python
import pypalmsens as ps

with ps.connect() as manager:
    handle = ps.on_curve_new_data(print)
    manager.measure(ps.CyclicVoltammetry())
    handle.cancel()
```

See the [event event handling documentation](https://dev.palmsens.com/python/latest/_attachments/events/) for more information.

### Loading and saving data

[`load_measurement()`][pypalmsens.load_measurement] and [`save_measurement()`][pypalmsens.save_measurement] are wrappers around load/save_session_file, that
make it more convenient to work with single measurements.

```pycon
>>> measurement = ps.load_measurement('cv.pssession')
>>> ps.save_measurement('cv_copy.pssession', measurement)
```

You can now also load data from the data stream added in [version 1.10](https://dev.palmsens.com/python/latest/_attachments/releases/#pypalmsens-110).
Use [`pypalmsens.load_stream_file()`][pypalmsens.load_stream_file] to load such files. The resulting data structure resembles that [`pypalmsens.data.Measurement`][pypalmsens.data.Measurement], but it is much smaller in scope, and lacks some of the more advanced features.

See the [documentation](https://dev.palmsens.com/python/latest/_attachments/measuring/#load-stream-data) for more information.

### Internal storage

This release adds an interface to read, manage, load, remove files from the internal storage on supported PalmSens devices.

Three new classes were added to the api:

- [`pypalmsens.DeviceFileSystem`][pypalmsens.DeviceFileSystem]
- [`pypalmsens.DeviceFileSystemAsync`][pypalmsens.DeviceFileSystemAsync]
- [`pypalmsens.DevicePath`][pypalmsens.DevicePath]

For example, to download a measurement off the device:

```pycon
>>> import pypalmsens as ps
>>> instrument, *_ = ps.discover()

>>> with ps.DeviceFileSystem(instrument) as fs:
...     files = list(fs.listdir())
...     path = files[0]
...     measurement = fs.load_measurement(path)

>>> files
[DevicePath('Measurements/04-08-2026/LSV-16-02-20-0.dmeas'),
 DevicePath('Measurements/04-08-2026/LSV-16-06-26-0.dmeas'),
 DevicePath('Measurements/04-08-2026/LSV-16-06-47-0.dmeas'),
 ...]

>>> measurement
Measurement(title=Linear Sweep Voltammetry, timestamp=0001-01-01T00:00:00, device=EmStat4LR)

```

See the [Internal storage documentation](https://dev.palmsens.com/python/latest/_attachments/events/) for more information.


### Comm protocol

This release adds a communication interface class to write / read directly to the device using the [Communication protocol](https://dev.palmsens.com/comm_es4/latest/comm/comm_main.html#ch_crc_examples). You can use the Communication protocol to directly query/manipulate the state of your device, e.g. setting registers, file operations, and sending scripts.

Two new classes were added to the api:

- [`pypalmsens.CommProtocol`][pypalmsens.CommProtocol]
- [`pypalmsens.CommProtocolAsync`][pypalmsens.CommProtocolAsync]

For example, to query the firmware version string:

```pycon
>>> import pypalmsens as ps
>>> instrument, *_ = ps.discover()
>>> with ps.CommProtocol(instrument) as comm:
>>>     result = comm.query('t')
>>> result
'es4_lr1500#Mar 12 2026 14:28:01\nR*'  # Firmware version
```

Or send methodscript:

```pycon
>>> script = 'send_string "Hello world!"'
>>> with ps.CommProtocol(instrument) as comm:
>>>     result = comm.run_methodscript(script)
>>> result
'THello world!\n'
```

A high level [`query()`][pypalmsens.InstrumentManager.query] method is available on the [`InstrumentManager`][pypalmsens.InstrumentManager], for example:

```pycon
>>> with ps.connect() as manager:
>>>     result = manager.query('i')
>>> result
'ES4LR20B0008'  # serial number
```

See the [Communication protocol documentation](https://dev.palmsens.com/python/latest/_attachments/events/) for more information.


### MethodSCRIPT

Support for MethodSCRIPT improved as well. Scripts are now validated, so using keywords that do not exist will raise a SyntaxError:

```pycon
>>> import pypalmsens as ps
>>> ps.MethodScript(script='foo')
SyntaxError: line 1:0: mismatched input 'foo' expecting {<EOF>, 'var', 'array', ...}
```

### What's changed

- Fix sampling time and eq time not updating when loading EIS/GEIS methods ([#406](https://github.com/palmsens/palmsens-sdk/pull/406))
- Add validation for `pypalmsens.MethodScript` scripts ([#400](https://github.com/palmsens/palmsens-sdk/pull/400))
- Fix type hint typo ([#414](https://github.com/palmsens/palmsens-sdk/pull/414))
- Support custom units in MethodScript ([#415](https://github.com/palmsens/palmsens-sdk/pull/415))
- Add metadata export from data models for Battery Cycling dashboard ([#382](https://github.com/palmsens/palmsens-sdk/pull/382))
- Allow floats to be set in fields for energy methods ([#416](https://github.com/palmsens/palmsens-sdk/pull/416))
- Small improvements to energy methods compatibility ([#417](https://github.com/palmsens/palmsens-sdk/pull/417))
- Add reader for data stream ([#418](https://github.com/palmsens/palmsens-sdk/pull/418))
- Add support for internal storage ([#420](https://github.com/palmsens/palmsens-sdk/pull/420))
- Add support for PalmSens 4 in `DeviceFileSystem(Async)` ([#424](https://github.com/palmsens/palmsens-sdk/pull/424))
- Add interface for communication protocol commands ([#425](https://github.com/palmsens/palmsens-sdk/pull/425))
- Rename internal methods ([#428](https://github.com/palmsens/palmsens-sdk/pull/428))
- Add event emitter style registration for callbacks ([#409](https://github.com/palmsens/palmsens-sdk/pull/409), [#410](https://github.com/palmsens/palmsens-sdk/pull/410), [#431](https://github.com/palmsens/palmsens-sdk/pull/431))
- Disable status when idle by default ([#436](https://github.com/palmsens/palmsens-sdk/pull/436))
- Add save/load_measurement to public api ([#442](https://github.com/palmsens/palmsens-sdk/pull/442))
- Use sequence unpacking when discovering instruments ([#443](https://github.com/palmsens/palmsens-sdk/pull/443))
- Re-raise .NET exception as FileNotFound ([#448](https://github.com/palmsens/palmsens-sdk/pull/448))
- Set encoding for stream reader to Encoding.Unicode (UTF-16LE) ([#449](https://github.com/palmsens/palmsens-sdk/pull/449))


## PyPalmSens 1.10.1

> :fontawesome-brands-github: <a href="https://github.com/palmsens/palmsens-sdk/releases/tag/python-1.10.1">python-1.10.1</a>
| :fontawesome-brands-python: <a href="https://pypi.org/project/pypalmsens/1.10.1">pypalmsens-1.10.1</a>
| :fontawesome-solid-calendar: 2026-06-29

This release fixes a crash in 1.10.0 when importing PyPalmSens.

### What's changed

- Add templates to MANIFEST.in ([#403](https://github.com/palmsens/palmsens-sdk/pull/403))


## PyPalmSens 1.10.0

> :fontawesome-brands-github: <a href="https://github.com/palmsens/palmsens-sdk/releases/tag/python-1.10">python-1.10</a>
| :fontawesome-brands-python: <a href="https://pypi.org/project/pypalmsens/1.10">pypalmsens-1.10</a>
| :fontawesome-solid-calendar: 2026-06-04

### Support Python 3.14

This release of PyPalmSens supports Python 3.14, thanks to the release of [pythonnet 3.1.0](https://github.com/pythonnet/pythonnet/releases/tag/v3.1.0).

### Add experimental energy submodule

We added 3 new methods for energy and battery research:

- [ps.energy.experimental_BatteryCycling](https://dev.palmsens.com/python/latest/_attachments/reference/energy/battery_cycling/#pypalmsens.energy.experimental_BatteryCycling) (CC-CV-CC)
- [ps.energy.experimental_ConstantPower](https://dev.palmsens.com/python/latest/_attachments/reference/energy/constant_power/#pypalmsens.energy.experimental_ConstantPower) (Discharge at constant power)
- [ps.energy.experimental_ConstantResistance](https://dev.palmsens.com/python/latest/_attachments/reference/energy/constant_resistance/#pypalmsens.energy.experimental_ConstantResistance) (Discharge at constant resistance)

These classes are implemented in MethodSCRIPT. This is a new way of adding methods to PyPalmSens that we are experimenting with.
Therefore these classes are experimental (hence the `experimental_` prefix). This means we're still working on them and trying to understand how to best incorporate them in the code.

That means these classes may change in the future. If you use these methods, we welcome any feedback and suggestions before making them a permanent part of PyPalmSens.

See [the documentation for more information](https://dev.palmsens.com/python/latest/_attachments/reference/energy/).

### Add streaming data

With this release, PyPalmSens can auto-save all data directly to a file. This is helpful for:

- Streaming data to other processes
- Data recovery
- Tracking Long-running measurements

To make use of this feature, pass a file name to the measure function:

```python
import pypalmsens as ps

ps.measure(ps.CyclicVoltammetry(), stream='data.jsonl')
```

See the [documentation for more information](https://dev.palmsens.com/python/latest/_attachments/measuring/#streaming-data-to-a-file)

This required a big refactor of the callback system. We intend to expand this feature in a [future release](https://github.com/palmsens/palmsens-sdk/issues/392).

### Nexus support on Mac and Linux

[PyPalmSens 1.8.0](https://github.com/palmsens/palmsens-sdk/releases/tag/python-1.8.0) added support for Nexus over TCP/IP using the `from_ip` method, but for Windows only. This release extends support for Mac and Linux.

### What's changed

- Add support for cell on ([#371](https://github.com/palmsens/palmsens-sdk/pull/371))
- Raise Attribute error for module `__getattr__` ([#377](https://github.com/palmsens/palmsens-sdk/pull/377))
- Add method to serialize method parameters ([#378](https://github.com/palmsens/palmsens-sdk/pull/378))
- Add literal scan/frequency types ([#380](https://github.com/palmsens/palmsens-sdk/pull/380))
- Add support for Python 3.14 ([#381](https://github.com/palmsens/palmsens-sdk/pull/381))
- Add experimental BatteryCycling technique ([#379](https://github.com/palmsens/palmsens-sdk/pull/379))
- Update types and type checking ([#383](https://github.com/palmsens/palmsens-sdk/pull/383))
- Add linux support for connecting over TCP\IP ([#388](https://github.com/palmsens/palmsens-sdk/pull/388))
- Fix double newlines in serialize to `.psmethod` ([#389](https://github.com/palmsens/palmsens-sdk/pull/389))
- Update Python version in test workfrow to 3.14 ([#390](https://github.com/palmsens/palmsens-sdk/pull/390))
- Add streaming data for live measurements ([#386](https://github.com/palmsens/palmsens-sdk/pull/386))
- Add missing fields for the GEIS technique ([#393](https://github.com/palmsens/palmsens-sdk/pull/393))
- Add ConstantPower and ConstantResistance methods ([#394](https://github.com/palmsens/palmsens-sdk/pull/394))

## PyPalmSens 1.9.0

> :fontawesome-brands-github: <a href="https://github.com/palmsens/palmsens-sdk/releases/tag/python-1.9.0">python-1.9.0</a>
| :fontawesome-brands-python: <a href="https://pypi.org/project/pypalmsens/1.9.0">pypalmsens-1.9.0</a>
| :fontawesome-solid-calendar: 2026-05-11

### Corrosion methods

This release adds support for corrosion methods to PyPalmSens. This is mostly a compatibilitey update, so that corrosion data can be read into PyPalmSens. Functionally these methods are exactly the same as the corresponding regular classes. See the [documentation](https://dev.palmsens.com/python/latest/_attachments/reference/corrosion/) for more information.

- `pypalmsens.corrosion.CorrosionPotential`
- `pypalmsens.corrosion.CyclicPolarization`
- `pypalmsens.corrosion.Galvanostatic`
- `pypalmsens.corrosion.LinearPolarization`
- `pypalmsens.corrosion.Potentiostatic`
- `pypalmsens.corrosion.ElectrochemicalImpedanceSpectroscopy`

### Capabilities

You can now retrieve instrument capabilities using [`InstrumentManager.capabilities`](https://dev.palmsens.com/python/latest/_attachments/reference/instrument/#pypalmsens.InstrumentManager.capabilities).
This provides information on device features, firmware versions, supported current and potential ranges, and other information.

```pycon
>>> import pypalmsens as ps

>>> with ps.connect() as manager:
...     capabilities = manager.capabilities

>>> capabilities
Capabilities(device_type='EmStat4LR', firmware_version=1.5, ...)
```

### Estimated duration

Get the estimated measurement duration using [`InstrumentManager.get_estimated_duration()`](https://dev.palmsens.com/python/latest/_attachments/reference/instrument/#pypalmsens.InstrumentManager.get_estimated_duration):

```pycon
>>> import pypalmsens as ps

>>> method = ps.CyclicVoltammetry()

>>> with ps.connect() as manager:
...     print(manager.get_estimated_duration(method))
2.099
```

### Mixed Mode API changes

This release makes a few changes to the API for Mixed Mode.

- `pypalmsens.mixed_mode.MixedMode` is available from the root level (`pypalmsens.MixedMode`) for consistency with other techniques. Stages are available from `pypalmsens.stages`.

```python
import pypalmsens as ps

# old
ps.mixed_mode.MixedMode(stages=[ps.mixed_mode.ConstantE()])
# new
ps.MixedMode(stages=[ps.stages.ConstantE()])
```

See https://dev.palmsens.com/python/latest/_attachments/reference/methods/mixed_mode/

The old paths now emit `DeprecationWarnings`. They will be removed in a later version.

### What's changed

- Add wrappers for corrosion methods ([#341](https://github.com/palmsens/palmsens-sdk/pull/341))
- Move `get_estimated_duration` to instrument manager ([#342](https://github.com/palmsens/palmsens-sdk/pull/342))
- Add support for capabilities ([#346](https://github.com/palmsens/palmsens-sdk/pull/346))
- Use EILevel for MSP methods ([#351](https://github.com/palmsens/palmsens-sdk/pull/351))
- Min sampling time must be greater than 0 for Impedance ([#354](https://github.com/palmsens/palmsens-sdk/pull/354))
- Add `__getitem__` and `__contains__` magic methods to pool ([#355](https://github.com/palmsens/palmsens-sdk/pull/355))
- Move converters and types to root module ([#356](https://github.com/palmsens/palmsens-sdk/pull/356))
- Update user API (types and mixed mode) ([#357](https://github.com/palmsens/palmsens-sdk/pull/357))
- Update mixed mode method listing in documentation ([#360](https://github.com/palmsens/palmsens-sdk/pull/360))
- Add `status()` method for `IntrumentPool` ([#361](https://github.com/palmsens/palmsens-sdk/pull/361))

## PyPalmSens 1.8.1

> :fontawesome-brands-github: <a href="https://github.com/palmsens/palmsens-sdk/releases/tag/python-1.8.1">python-1.8.1</a>
| :fontawesome-brands-python: <a href="https://pypi.org/project/pypalmsens/1.8.1">pypalmsens-1.8.1</a>
| :fontawesome-solid-calendar: 2026-10-04

This is a small bugfix release

### What's Changed

* Add retry function to `pool.connect()` by [@stefsmeets](https://github.com/stefsmeets) in [#334](https://github.com/palmsens/palmsens-sdk/pull/334)
* Fix `DataSet.to_dict()` crash for datasets with no current by [@stefsmeets](https://github.com/stefsmeets) in [#338](https://github.com/palmsens/palmsens-sdk/pull/338)

## PyPalmSens 1.8.0

> :fontawesome-brands-github: <a href="https://github.com/palmsens/palmsens-sdk/releases/tag/python-1.8.0">python-1.8.0</a>
| :fontawesome-brands-python: <a href="https://pypi.org/project/pypalmsens/1.8.0">pypalmsens-1.8.0</a>
| :fontawesome-solid-calendar: 2026-03-26

This is a relatively small release that adds support for the PalmSens Nexus on Windows. This release also updates the PalmSens dotnet libraries to 5.13.011, which brings a bunch of small fixes and improvements.

### Nexus support

If you are using a Nexus, you can now connect to it via TCP/IP:

```pycon
>>> import pypalmsens as ps

>>> instrument = ps.Instrument.from_ip('192.168.1.123')
>>> instrument
Instrument(name='192.168.1.123', interface='tcp')
>>> with ps.connect(instrument) as manager:
...     print(manager.get_instrument_serial())
NEXUS24C0029
```

For more information, see [the documentation](https://dev.palmsens.com/python/latest/_attachments/measuring/#connecting-via-ethernet).

### What's Changed

* Update PalmSens.Core libraries to 5.13.011 by [@stefsmeets](https://github.com/stefsmeets) in [#281](https://github.com/palmsens/palmsens-sdk/pull/281)
* Fix rare crash when deleting Zone.Identifier by [@stefsmeets](https://github.com/stefsmeets) in [#309](https://github.com/palmsens/palmsens-sdk/pull/309)
* Add generic structure/unstructure using type adapter by [@stefsmeets](https://github.com/stefsmeets) in [#303](https://github.com/palmsens/palmsens-sdk/pull/303)
* Add seperate dependencies for assemblies by [@stefsmeets](https://github.com/stefsmeets) in [#308](https://github.com/palmsens/palmsens-sdk/pull/308)
* Add Nexus support by [@stefsmeets](https://github.com/stefsmeets) in [#328](https://github.com/palmsens/palmsens-sdk/pull/328)


## PyPalmSens 1.7.1

> :fontawesome-brands-github: <a href="https://github.com/palmsens/palmsens-sdk/releases/tag/python-1.7.1">python-1.7.1</a>
| :fontawesome-brands-python: <a href="https://pypi.org/project/pypalmsens/1.7.1">pypalmsens-1.7.1</a>
| :fontawesome-solid-calendar: 2026-02-24

This is a small release that adds a way to connect to a serial port directly, see [the docs for more information](https://dev.palmsens.com/python/latest/_attachments/measuring/#connecting-to-a-serial-port).

```python
import pypalmsens as ps

instrument = ps.Instrument.from_port('COM4')
ps.measure(ps.CyclicVoltammetry(), instrument=instrument)
```

### What's Changed

* Add AllowedMethods literal string by [@stefsmeets](https://github.com/stefsmeets) in [#291](https://github.com/palmsens/palmsens-sdk/pull/291)
* Refactor and add method to connect to comport by [@stefsmeets](https://github.com/stefsmeets) in [#298](https://github.com/palmsens/palmsens-sdk/pull/298)

## PyPalmSens 1.7.0

> :fontawesome-brands-github: <a href="https://github.com/palmsens/palmsens-sdk/releases/tag/python-1.7.0">python-1.7.0</a>
| :fontawesome-brands-python: <a href="https://pypi.org/project/pypalmsens/1.7.0">pypalmsens-1.7.0</a>
| :fontawesome-solid-calendar: 2026-02-20

### Current and potential readings

This release revises how to access current reading and potential reading data (https://github.com/palmsens/palmsens-sdk/pull/279).

It exposes the data in the concrete values in the underlying DataArray by adding 2 new derived classes derived from `ps.data.DataArray`:
- [CurrentArray](https://dev.palmsens.com/python/latest/_attachments/reference/data/#pypalmsens.data.CurrentArray)
- [PotentialArray](https://dev.palmsens.com/python/latest/_attachments/reference/data/#pypalmsens.data.PotentialArray)

These arrays have methods to get the current / potential reading data directly, e.g. for current readings:

```python
current = measurement.dataset['Current']
current.current()
current.current_range()
current.current_in_range()
current.timing_status()
current.reading_status()
current.current_readings()
current.to_dict()
```

And for potential readings:

```python
potential = measurement.dataset['Potential']
potential.potential()
potential.potential_range()
potential.potential_in_range()
potential.timing_status()
potential.reading_status()
potential.potential_reading()
potential.to_dict()
```

See [the documentation](https://dev.palmsens.com/python/latest/_attachments/data/#currentarray) for more information.

### Supported methods and current ranges

New methods on `InstrumentManager(Async)` to get the supported methods and current ranges (https://github.com/palmsens/palmsens-sdk/pull/279). See [the docs](https://dev.palmsens.com/python/latest/_attachments/reference/instrument/#pypalmsens.InstrumentManager.supported_applied_current_ranges) for more information.

```pycon
>>> import pypalmsens as ps
>>> manager = ps.connect()
>>> manager.supported_methods()
['lsv', 'dpv', 'swv', ..., 'mm', 'ms', 'pot']

>>> manager.supported_current_ranges()
['100nA', '1uA', '10uA', '100uA', '1mA', '10mA', '100mA']

>>> manager.supported_potential_ranges()
['50mV', '100mV', '200mV', '500mV', '1V']

>>> manager.supported_applied_current_ranges()
['1uA', '100uA', '10mA', '100mA']

>>> manager.supported_bipot_ranges()
[]
```

### Multichannel improvements

If you have a multichannel instrument, this release has 2 important changes.

1. We added support for hardware sync with MethodScript (https://github.com/palmsens/palmsens-sdk/pull/283). PyPalmSens will now recognize if you have set `set_channel_sync 1` in your script, and set up the main/follower channels.
2. More callbacks! `InstrumentPool.measure()` / `InstrumentPoolAsync.measure()` now supports passing a list of callbacks, so you can call a different function for every channel (https://github.com/palmsens/palmsens-sdk/pull/271). See [this link](https://dev.palmsens.com/python/latest/_attachments/examples/#multichannel_basic) for an example.

### What's Changed

* Add supported methods/ranges to instrument manager by [@stefsmeets](https://github.com/stefsmeets) in [#265](https://github.com/palmsens/palmsens-sdk/pull/265)
* Add methods to read/write methodscript file by [@stefsmeets](https://github.com/stefsmeets) in [#266](https://github.com/palmsens/palmsens-sdk/pull/266)
* Fix mistake in circuit fitting docs by [@stefsmeets](https://github.com/stefsmeets) in [#275](https://github.com/palmsens/palmsens-sdk/pull/275)
* Fix lost datapoints in CalbackData.new_datapoints()` by [@stefsmeets](https://github.com/stefsmeets) in [#278](https://github.com/palmsens/palmsens-sdk/pull/278)
* Revise access to CurrentReading/PotentialReading data by [@stefsmeets](https://github.com/stefsmeets) in [#279](https://github.com/palmsens/palmsens-sdk/pull/279)
* Refactor ArrayType -> Literal and remove accessors from Dataset by [@stefsmeets](https://github.com/stefsmeets) in [#280](https://github.com/palmsens/palmsens-sdk/pull/280)
* Add support for hardware sync with MethodScript by [@stefsmeets](https://github.com/stefsmeets) in [#283](https://github.com/palmsens/palmsens-sdk/pull/283)
* Specify callback per channel in instrument pool by [@stefsmeets](https://github.com/stefsmeets) in [#271](https://github.com/palmsens/palmsens-sdk/pull/271)


## PyPalmSens 1.6.1

> :fontawesome-brands-github: <a href="https://github.com/palmsens/palmsens-sdk/releases/tag/python-1.6.1">python-1.6.1</a>
| :fontawesome-brands-python: <a href="https://pypi.org/project/pypalmsens/1.6.1">pypalmsens-1.6.1</a>
| :fontawesome-solid-calendar: 2026-01-23

This is a patch release that adds support for setting measurement triggers for Mixed Mode measurements.

The API for setting measurement triggers for stages is the same as for methods:

```python
import pypalmsens as ps

method = ps.mixed_mode.MixedMode(
    stages=[{'stage_type': 'ConstantE', 'measurement_triggers': {'d0': True, 'd1': True}}]
)
```

### What's Changed

* Support digital triggers in MixedMode by [@stefsmeets](https://github.com/stefsmeets) in [#259](https://github.com/palmsens/palmsens-sdk/pull/259)


## PyPalmSens 1.6.0

> :fontawesome-brands-github: <a href="https://github.com/palmsens/palmsens-sdk/releases/tag/python-1.6.0">python-1.6.0</a>
| :fontawesome-brands-python: <a href="https://pypi.org/project/pypalmsens/1.6.0">pypalmsens-1.6.0</a>
| :fontawesome-solid-calendar: 2026-01-09

### Measurement callbacks

This release changes how callbacks work. The callback now receives a dataclass, making it easier to integrate into your workflows. If you use callbacks, this may require small changes to your code. See [the documentation](https://dev.palmsens.com/python/latest/_attachments/measuring/#callback), [the API reference](https://dev.palmsens.com/python/latest/_attachments/reference/data/#pypalmsens.data.CallbackData) or one of [the examples](https://dev.palmsens.com/python/latest/_attachments/examples/) for more information.

```pycon
>>> def callback(data):
...    print({'start': data.start, 'x': data.x[data.start:], 'y': data.y[data.start:]})

>>> manager.measure(method, callback=callback)
{'start': 0, 'x': [0.00, 0.01, 0.02], 'y': [-305.055, -740.935, -750.604]}
```

### Reading idle status

You can pass register a callback to the instrument manager to get updates from the idle status/current/bipot/aux updates. These are also passed as data classes. You can also use the callback to retrieve data during the pretreatment (conditioning and depositing) phases. See [this example](https://dev.palmsens.com/python/latest/_attachments/examples/#status_callback) or checkout the [documentation](https://dev.palmsens.com/python/latest/_attachments/measuring/#idle_status_updates).

```pycon
>>> import pypalmsens as ps
>>> import asyncio

>>> async def main():
...     async with await ps.connect_async() as manager:
...         handle = manager.on_receive_status(print)
...         await asyncio.sleep(5)
...         handle.cancel()

>>> asyncio.run(main())
{'state': 'Idle', 'current': '0.000 * 1uA', 'potential': '0.527 V'}
{'state': 'Idle', 'current': '0.000 * 1uA', 'potential': '0.526 V'}
{'state': 'Idle', 'current': '0.000 * 1uA', 'potential': '0.526 V'}
```

### Fixing Bipot settings

Finally, this release fixes a bug when setting the BiPot, causing the setting not to register. This has been rectified. See [the documentation](https://dev.palmsens.com/python/latest/_attachments/reference/methods/settings/#pypalmsens.settings.BiPot) or #222 for more information.

Note that the syntax for setting the bipot current range has changed, more in line with the rest of the code. Bipot now expects a fixed current range by default, which is the expected setting for almost all devices:

```python
bipot = ps.settings.BiPot(current_range='1uA')
```

For autoranging bipot (only available on the Nexus), you can use:

```python
bipot = ps.settings.BiPot(
    current_range={'min': '1uA', 'max': '10mA', 'start': '1mA'},
)
```

### What's Changed

* Return data arrays for callbacks by [@stefsmeets](https://github.com/stefsmeets) in [#219](https://github.com/palmsens/palmsens-sdk/pull/219)
* Implement callback for Idle Status events by [@stefsmeets](https://github.com/stefsmeets) in [#223](https://github.com/palmsens/palmsens-sdk/pull/223)
* Add timing/reading status and current ranges to DataArray by [@stefsmeets](https://github.com/stefsmeets) in [#226](https://github.com/palmsens/palmsens-sdk/pull/226)
* Make bipot configurable for CV and set default to fixed CR by [@stefsmeets](https://github.com/stefsmeets) in [#222](https://github.com/palmsens/palmsens-sdk/pull/222)


## PyPalmSens 1.5.0

> :fontawesome-brands-github: <a href="https://github.com/palmsens/palmsens-sdk/releases/tag/python-1.5.0">python-1.5.0</a>
| :fontawesome-brands-python: <a href="https://pypi.org/project/pypalmsens/1.5.0">pypalmsens-1.5.0</a>
| :fontawesome-solid-calendar: 2025-12-19

### Validation

This release brings improvements to how the methods are defined. We migrated to [Pydantic](https://docs.pydantic.dev/latest/) to define methods. Pydantic offers automatic runtime validations against the type specification. This makes it more robust for user facing configs.

All values set on the methods are automatically validated, and converted to the correct type where possible. This protects against mistakes and typos.

For example:

```pycon
>>> cv = ps.CyclicVoltammetry(scanraet=2.0)
scanraet
  Extra inputs are not permitted [type=extra_forbidden, input_value=1.0, input_type=float]
    For further information visit https://errors.pydantic.dev/2.12/v/extra_forbidden
```

For more examples, see [the documentation](https://dev.palmsens.com/python/latest/_attachments/methods/#validation).

### Specifying current / potential ranges

We also changed how current and potential ranges are defined. From this release onwards, current ranges should be specified as strings. This means less typing, and makes the code more readable.

So instead of using:

```python
cv = ps.CyclicVoltammetry(
    current_range=ps.settings.CurrentRange(
        min=ps.settings.CURRENT_RANGE.cr_1_uA,
        max=ps.settings.CURRENT_RANGE.cr_10_mA,
    )
)
```

You can pass the current range directly as a dictionary of strings:

```python
cv = ps.CyclicVoltammetry(current_range={'min': '1uA', 'max': '10mA'})
```

A list of allowed values is available via:

- `ps.settings.AllowedCurrentRanges`
- `ps.settings.AllowedPotentialRanges`

Thanks to how the methods are validated, a warning will be raised if an incorrect value is passed:

```pycon
>>> ps.CyclicVoltammetry(current_range={'start': 'fail'})
ValidationError: 1 validation error for CyclicVoltammetry
current_range.start
  Input should be '100pA', '1nA', '10nA', '100nA', '1uA', '10uA', '100uA', '1mA', '10mA', '100mA', '2uA', '4uA', '8uA', '16uA', '32uA', '63uA', '125uA', '250uA', '500uA', '5mA', '6uA', '13uA', '25uA', '50uA', '200uA' or '1A' [type=literal_error, input_value='fail', input_type=str]
    For further information visit https://errors.pydantic.dev/2.12/v/literal_error
```

### What's Changed

* Forbid extra keys in structure by [@stefsmeets](https://github.com/stefsmeets) in [#201](https://github.com/palmsens/palmsens-sdk/pull/201)
* Improve firmware warning by [@stefsmeets](https://github.com/stefsmeets) in [#202](https://github.com/palmsens/palmsens-sdk/pull/202)
* Add regression test for aux input by [@stefsmeets](https://github.com/stefsmeets) in [#205](https://github.com/palmsens/palmsens-sdk/pull/205)
* Add validation to method classes by [@stefsmeets](https://github.com/stefsmeets) in [#210](https://github.com/palmsens/palmsens-sdk/pull/210)
* Use literal strings for config objects by [@stefsmeets](https://github.com/stefsmeets) in [#206](https://github.com/palmsens/palmsens-sdk/pull/206)


## PyPalmSens 1.4.0

> :fontawesome-brands-github: <a href="https://github.com/palmsens/palmsens-sdk/releases/tag/python-1.4.0">python-1.4.0</a>
| :fontawesome-brands-python: <a href="https://pypi.org/project/pypalmsens/1.4.0">pypalmsens-1.4.0</a>
| :fontawesome-solid-calendar: 2025-12-04

The goal for this release is to remove friction when you are getting started with `PyPalmSens`.

### New measurement command

We added a new top-level function `measure()` (and `measure_async()`) which will connect to the USB device and start a measurement:

```pycon
>>> import pypalmsens as ps

>>> method = ps.ChronoAmperometry(
...     interval_time=0.01,
...     potential=1.0,
...     run_time=10.0,
... )

>>> ps.measure(method)
Measurement(title=Chronoamperometry, timestamp=17-Nov-25 13:42:16, device=EmStat4HR)
```

### Easier to add a callback

The measure function takes a callback as an argument, so you can use this cool one-liner to impress your friends:

```pycon
>>> import pypalmsens as ps
>>> ps.measure(ps.CyclicVoltammetry(), callback=print)
```

This change also affects all other `measure()` methods, like `InstrumentManager.measure()` and `InstrumentPool.measure()`.

```pycon
>>> ...
>>> with ps.connect() as manager:
...     measurement = manager.measure(method, callback=new_data_callback)
```

As a result, passing the callback directly to these class instantiators has been deprecated.

### Scan for for FTDI devices by default

`pypalmsens.discover()` unexpectedly returning an empty list was a common source of confusion for Linux users . The reason is that some instruments (e.g. EmStat Pico or MultiPalmsens4) use an FTDI chip which require additional drivers. We now scan for FTDI devices by default, and instead show a warning message explaining what to do if drivers are missing.

You can turn this warning off with (`ps.discover(ftdi=False)`).

See the driver compatibility list [here](https://dev.palmsens.com/python/latest/_attachments/installation/#compatibility).

### Improved error handling and locking

We also refactored the `InstrumentManager` / `InstrumentManagerAsync` to reduce the amount of duplicated code to not silently swallow errors. The result is better error handling and management of instrument resources. This change won't be directly noticable, but makes the code easier to work with and maintain in the long run.

### Better support for linux

As a result of the above change, compatibility with linux also improved. All techniques should now work as expected. If you run into any issues, [let us know](https://github.com/palmsens/palmsens-sdk/issues/60).

### What's Changed

* Add `pypalmsens.measure` method and improve connection handling by [@stefsmeets](https://github.com/stefsmeets) in [#173](https://github.com/palmsens/palmsens-sdk/pull/173)
* Scan for ftdi devices by default by [@stefsmeets](https://github.com/stefsmeets) in [#183](https://github.com/palmsens/palmsens-sdk/pull/183)
* Add locking to InstrumentManager by [@stefsmeets](https://github.com/stefsmeets) in [#184](https://github.com/palmsens/palmsens-sdk/pull/184)
* Update docstrings for methods and method settings by [@stefsmeets](https://github.com/stefsmeets) in [#180](https://github.com/palmsens/palmsens-sdk/pull/180)
* Single-source measurement code by [@stefsmeets](https://github.com/stefsmeets) in [#188](https://github.com/palmsens/palmsens-sdk/pull/188)
* Generate python docs using mkdocs by [@stefsmeets](https://github.com/stefsmeets) in [#169](https://github.com/palmsens/palmsens-sdk/pull/169)
* Fix missing css in Python api reference by [@stefsmeets](https://github.com/stefsmeets) in [#177](https://github.com/palmsens/palmsens-sdk/pull/177)
* Fix method pages not showing up by [@stefsmeets](https://github.com/stefsmeets) in [#187](https://github.com/palmsens/palmsens-sdk/pull/187)


## PyPalmSens 1.3.3

> :fontawesome-brands-github: <a href="https://github.com/palmsens/palmsens-sdk/releases/tag/python-1.3.3">python-1.3.3</a>
| :fontawesome-brands-python: <a href="https://pypi.org/project/pypalmsens/1.3.3">pypalmsens-1.3.3</a>
| :fontawesome-solid-calendar: 2025-11-14

This release updates the PalmSens dotnet libraries to the latest version. This fixes a bug on Windows that caused measurements to hang when 'record_auxiliary_input' was enabled.

This release also adds [type stubs](https://mypy.readthedocs.io/en/stable/stubs.html) for the PalmSens .NET library, which helps with autocomplete and type checking in your IDE.

### What's Changed

* Add type stubs for PalmSens .NET library by [@stefsmeets](https://github.com/stefsmeets) in [#145](https://github.com/palmsens/palmsens-sdk/pull/145)
* Update PalmSens dlls to the latest version by [@stefsmeets](https://github.com/stefsmeets) in [#165](https://github.com/palmsens/palmsens-sdk/pull/165)
* Update type stubs by [@stefsmeets](https://github.com/stefsmeets) in [#167](https://github.com/palmsens/palmsens-sdk/pull/167)


## PyPalmSens 1.3.2

> :fontawesome-brands-github: <a href="https://github.com/palmsens/palmsens-sdk/releases/tag/python-1.3.2">python-1.3.2</a>
| :fontawesome-brands-python: <a href="https://pypi.org/project/pypalmsens/1.3.2">pypalmsens-1.3.2</a>
| :fontawesome-solid-calendar: 2025-11-07

This release adds the option to do potential and time scans with EIS.

Single frequency scan:

```python
method = ps.ElectrochemicalImpedanceSpectroscopy(
    scan_type='fixed',
    frequency_type='scan',
)
```

Multiple frequency scans repeated over a range of DC potential values:

```python
method = ps.ElectrochemicalImpedanceSpectroscopy(
    scan_type='potential',
    frequency_type='scan',
    begin_potential=-0.5,
    end_potential=0.5,
    step_potential=0.1,
)
```

Multiple frequency scans repeated over a time interval:

```python
method = ps.ElectrochemicalImpedanceSpectroscopy(
    scan_type='time',
    frequency_type='scan',
    run_time=10.0,
    interval_time=0.1,
)
```

Single frequency measurement repeated over a time interval:

```python
method = ps.ElectrochemicalImpedanceSpectroscopy(
    scan_type='time',
    frequency_type='fixed',
)
```

### What's Changed

* Expose Scan and Frequency scans in Python API by [@stefsmeets](https://github.com/stefsmeets) in [#153](https://github.com/palmsens/palmsens-sdk/pull/153)


## PyPalmSens 1.3.1

> :fontawesome-brands-github: <a href="https://github.com/palmsens/palmsens-sdk/releases/tag/python-1.3.1">python-1.3.1</a>
| :fontawesome-brands-python: <a href="https://pypi.org/project/pypalmsens/1.3.1">pypalmsens-1.3.1</a>
| :fontawesome-solid-calendar: 2025-10-31

This release focuses on improved support for Linux and MacOS. It contains new builds of the underlying PalmSens.Core .NET library for both x86-64 and arm. And the [documentation](../installation/) was updated with better installation instructions (e.g. for running the code on a Raspberry Pi).

### What's Changed

* Add MPAD technique by [@stefsmeets](https://github.com/stefsmeets) in [#125](https://github.com/palmsens/palmsens-sdk/pull/125)
* Fix pypalmsens arm linux builds by [@stefsmeets](https://github.com/stefsmeets) in [#134](https://github.com/palmsens/palmsens-sdk/pull/134)
* Refactor tests and add structure/unstructure methods by [@stefsmeets](https://github.com/stefsmeets) in [#141](https://github.com/palmsens/palmsens-sdk/pull/141)
* Fix default value for charge limits causing ChronoAmperometry to only collect 1 data point by [@stefsmeets](https://github.com/stefsmeets) in [#144](https://github.com/palmsens/palmsens-sdk/pull/144)

### Documentation

* Expand documentation for HW sync example by [@stefsmeets](https://github.com/stefsmeets) in [#137](https://github.com/palmsens/palmsens-sdk/pull/137)
* Update installation instructions for linux distros by [@stefsmeets](https://github.com/stefsmeets) in [#138](https://github.com/palmsens/palmsens-sdk/pull/138)


## PyPalmSens 1.2.2

> :fontawesome-brands-github: <a href="https://github.com/palmsens/palmsens-sdk/releases/tag/python-1.2.2">python-1.2.2</a>
| :fontawesome-brands-python: <a href="https://pypi.org/project/pypalmsens/1.2.2">pypalmsens-1.2.2</a>
| :fontawesome-solid-calendar: 2025-10-13

This release adds the following methods to PyPalmSens:

- Fast Cyclic Voltammetry
- AC Voltammetry
- Normal Pulse Voltammetry
- Fast Amperometry
- Pulsed Amperometric Detection
- Linear Sweep Potentiometry
- Multistep Potentiometry
- Stripping Chronopotentiometry
- Chronocoulometry
- Fast Impedance Spectroscopy
- Fast Galvanostatic Impedance Spectroscopy
- Mixed Mode

There is also a small backwards incompatible API change in some of the settings. Limits, triggers, and IR drop are now easier to define. See #117 for more information:

### Limits

```python
ps.settings.CurrentLimits(min=0, max=1)
ps.settings.PotentialLimits(min=0, max=1)
ps.settings.ChargeLimits(min=0, max=1)
```

### Ir Drop

```python
ps.settings.IrDropCompensation(resistance=0.5)
```

### Triggers

```python
ps.settings.EquilibrationTriggers(d1=True, d2=True)
ps.settings.MeasurementTriggers(d3=True)
ps.settings.DelayTriggers(delay=0.5, d0=True)
```

### What's Changed

* Add MixedMode python interface by [@stefsmeets](https://github.com/stefsmeets) in [#114](https://github.com/palmsens/palmsens-sdk/pull/114)
* Add methods by [@stefsmeets](https://github.com/stefsmeets) in [#109](https://github.com/palmsens/palmsens-sdk/pull/109)
* Simplify api triggers, limits, and ir drop settings by [@stefsmeets](https://github.com/stefsmeets) in [#117](https://github.com/palmsens/palmsens-sdk/pull/117)
* Improve testing for method reading / writing by [@stefsmeets](https://github.com/stefsmeets) in [#118](https://github.com/palmsens/palmsens-sdk/pull/118)
* Update mixed mode example with battery cycle by [@stefsmeets](https://github.com/stefsmeets) in [#119](https://github.com/palmsens/palmsens-sdk/pull/119)


## PyPalmSens 1.1.1

> :fontawesome-brands-github: <a href="https://github.com/palmsens/palmsens-sdk/releases/tag/python-1.1.1">python-1.1.1</a>
| :fontawesome-brands-python: <a href="https://pypi.org/project/pypalmsens/1.1.1">pypalmsens-1.1.1</a>
| :fontawesome-solid-calendar: 2025-10-06

This is a small patch release that adds support for the EMStat4X via the WinUSB protocol.

### What's Changed

* Add support for WinUSB devices (EMStat4X) by [@stefsmeets](https://github.com/stefsmeets) in [#110](https://github.com/palmsens/palmsens-sdk/pull/110)


## PyPalmSens 1.1.0

> :fontawesome-brands-github: <a href="https://github.com/palmsens/palmsens-sdk/releases/tag/python-1.1.0">python-1.1.0</a>
| :fontawesome-brands-python: <a href="https://pypi.org/project/pypalmsens/1.1.0">pypalmsens-1.1.0</a>
| :fontawesome-solid-calendar: 2025-09-23

The main change in this release is better support for multichannel experiments, making it simpler to manage a group of instruments. For example:

```python
import pypalmsens as ps

instruments = ps.discover()

with ps.InstrumentPool(instruments) as pool:
    measurements = pool.measure(method=method)
```

See the [documentation](https://dev.palmsens.com/python/latest/measuring.html#_multichannel_measurements) for more information.

### What's Changed

* Add InstrumentPool class by [@stefsmeets](https://github.com/stefsmeets) in [#95](https://github.com/palmsens/palmsens-sdk/pull/95)
* Update requirements.txt by [@stefsmeets](https://github.com/stefsmeets) in [#96](https://github.com/palmsens/palmsens-sdk/pull/96)
* Simplify ELevel dataclass by [@stefsmeets](https://github.com/stefsmeets) in [#97](https://github.com/palmsens/palmsens-sdk/pull/97)
* Shorten pypalmsens imports and clean up examples by [@stefsmeets](https://github.com/stefsmeets) in [#104](https://github.com/palmsens/palmsens-sdk/pull/104)
* Add workflow for publishing to pypi by [@stefsmeets](https://github.com/stefsmeets) in [#86](https://github.com/palmsens/palmsens-sdk/pull/86)


## PyPalmSens 1.0.0

> :fontawesome-brands-github: <a href="https://github.com/palmsens/palmsens-sdk/releases/tag/python-1.0.0">python-1.0.0</a>
| :fontawesome-brands-python: <a href="https://pypi.org/project/pypalmsens/1.0.0">pypalmsens-1.0.0</a>
| :fontawesome-solid-calendar: 2025-08-28

PyPalmSens is a Python library for automating electrochemistry experiments with your PalmSens instruments. It provides an intuitive Python API, making it straightforward to integrate into your Python workflows.

With PyPalmSens, you can:

- Connect to one or more instruments/channels
- Automate electrochemistry measurements
- Access and process measured data
- Analyze and manipulate data
- Perform peak detection
- Do Equivalent Circuit Fitting on impedance data
- Take manual control the cell
- Read and write method and data files
