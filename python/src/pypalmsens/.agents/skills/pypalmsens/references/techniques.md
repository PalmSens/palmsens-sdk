# Choosing a technique

Parameter lists are in each class docstring (`help(ps.CyclicVoltammetry)`) and the methods pages at
<https://dev.palmsens.com/python/latest/>. Pick the technique by goal, then read the docstring.

| Goal | Class |
|---|---|
| Current versus time at a fixed potential | `ChronoAmperometry` |
| Sequence of potential steps in one run | `MultiStepAmperometry` |
| Redox fingerprint scan | `LinearSweepVoltammetry` |
| Reversibility, peak separation over scans | `CyclicVoltammetry` |
| Trace-level sensitivity | `DifferentialPulseVoltammetry`, `SquareWaveVoltammetry`, `NormalPulseVoltammetry` |
| Open circuit potential, or potentials referenced to it | `OpenCircuitPotentiometry`; `versus_ocp={...}` on a voltammetric method |
| Potential versus time at fixed current | `ChronoPotentiometry`, `LinearSweepPotentiometry` |
| Charge passed | `ChronoCoulometry` |
| Impedance spectrum | `ElectrochemicalImpedanceSpectroscopy`, `GalvanostaticImpedanceSpectroscopy` |
| Sensor-array or pulled pulse schemes | `PulsedAmperometricDetection`, `MultiplePulseAmperometry`, `StrippingChronoPotentiometry` |
| Custom scripted sequence | `MethodScript` with `ps.stages` (MethodSCRIPT-capable instruments only) |
| Charge/discharge cycling | `MixedMode`, or `ps.energy` presets |
| Corrosion rates and potentials | `ps.corrosion` presets |

The `Fast*` variants trade data points for sampling rate on specific instruments only.

## Naming traps

Parameter names are not uniform, and pydantic rejects unknown ones:

- `scanrate` on CV/LSV/ACV, but `scan_rate` on DPV, NPV and LSP.
- `ChronoPotentiometry.current`, not `applied_current`.
- Current and potential ranges are literal strings (`'10uA'`, `'1mA'`). One string fixes min/max/start.
- Nested settings are plain dicts: `pretreatment={...}`, `versus_ocp={...}`, `general={...}`.
- `model_copy(update={...})` makes a variant of a configured method.

## Ask the device instead of guessing

```python
method.capability_errors(device_type)  # what the instrument rejects, as a list
method.supports(device_type)  # bool
```

Use the device type from `ps.discover()` or `measurement.device.type`. Methods are also validated when a
measurement starts, so early checks just give a better error.
