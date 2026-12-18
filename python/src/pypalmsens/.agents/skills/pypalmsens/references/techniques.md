# Choosing a technique

Every class and its full parameter list is on the docs' Techniques page and in the class docstring
(`help(ps.CyclicVoltammetry)`): <https://dev.palmsens.com/python/latest/>. Pick by goal, then read the
docstring.

| Goal | Class |
|---|---|
| Current versus time at a fixed potential | `ChronoAmperometry` (high-rate: `FastAmperometry`) |
| Sequence of potential steps in one run | `MultiStepAmperometry` |
| Redox fingerprint scan | `LinearSweepVoltammetry` |
| Reversibility, peak separation across scans | `CyclicVoltammetry` (fast scan rates: `FastCyclicVoltammetry`) |
| Trace-level sensitivity | `DifferentialPulseVoltammetry`, `SquareWaveVoltammetry`, `NormalPulseVoltammetry` |
| Small-signal / impedance titration of a redox couple | `ACVoltammetry` |
| Open circuit potential, or a method referenced to it | `OpenCircuitPotentiometry`; `versus_ocp={...}` on a voltammetric method |
| Potential versus time at a fixed (applied) current | `ChronoPotentiometry`, `LinearSweepPotentiometry`, `MultiStepPotentiometry` |
| Charge passed | `ChronoCoulometry` |
| Impedance spectrum | `ElectrochemicalImpedanceSpectroscopy`, `GalvanostaticImpedanceSpectroscopy` (and the `Fast*` pair) |
| Sensor arrays, pulsed detection schemes | `PulsedAmperometricDetection`, `MultiplePulseAmperometry` |
| Stripping / deposition-then-measure | `StrippingChronoPotentiometry` |
| Custom scripted sequence | `MethodScript` with `ps.stages` (MethodSCRIPT-capable instruments only) |
| Charge/discharge cycling, constant resistance | `MixedMode`, or the `ps.energy` presets (experimental, PyPalmSens-only) |
| Corrosion rates and potentials | `ps.corrosion` presets |

`Fast*` classes exist for voltammetry, amperometry and impedance. They are a separate class, not a flag:
check device support before assuming one (Fast CV, for instance, adds `n_avg_scans`, and Fast Impedance is
not the GSM).

## Naming traps

Parameter names are not uniform, and pydantic rejects unknown ones (`extra_forbidden`):

- `scanrate` on CV, Fast CV, ACV and the corrosion sweeps; **`scan_rate`** on DPV, NPV and LSP.
- `ChronoPotentiometry.current` (not `applied_current`), and it carries **both** `current_range` and
  `applied_current_range`.
- Current and potential ranges are literal strings (`'10uA'`, `'1mA'`, `'100pA'`) — one string fixes
  min, max and start; a dict sets them individually: `current_range={'max': '1mA', 'min': '100nA',
  'start': '100uA'}`.
- Nested settings are plain dicts: `pretreatment={...}`, `versus_ocp={...}` (e.g. `{'mode': 3,
  'max_ocp_time': 1}`), `general={...}`.
- Methods are mutable pydantic models: assign after construction (`cv.begin_potential = -1.0`),
  round-trip with `model_dump()` → `Cls(**dumped)` (compares equal), or derive a variant with
  `method.model_copy(update={'equilibration_time': 10.0})`.

## Check device support instead of guessing

```python
method.capability_errors('EmStat4HR')   # ['Unsupported current range value: min=\'100pA\'']
method.supports('PalmSens4')            # bool
```

Pass the **device type** string from `ps.discover()` or `measurement.device.type`, not a model object.
Methods are validated against the connected device when a measurement starts, so this is just an earlier, offline error. `ps.MethodScript()` on a PalmSens4 gives `'This device does not support method script'`.
