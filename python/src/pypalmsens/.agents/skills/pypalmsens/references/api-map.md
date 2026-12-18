# Module map

Authoritative list is the installed package: `sorted(pypalmsens.__all__)`. Signatures come from
`help(ps.<name>)`, which is the same docstring text as the online docs.

| Namespace | What lives there |
|---|---|
| `pypalmsens` (top level) | Discovery and connections (`discover`, `connect`, `measure`, `Instrument`, `InstrumentManager`, `InstrumentManagerAsync`, `InstrumentPool`, `InstrumentPoolAsync`, `CommProtocol`, `DeviceFileSystem`, `GPIO`), technique classes, file load/save functions. |
| `ps.settings` | Shared method settings: `General` (mains frequency, hardware sync, notes), `CurrentRange`, `PotentialRange`, `Pretreatment`, `VersusOCP`, `Multiplexer`, limits and triggers. |
| `ps.data` | Results: `Measurement`, `Curve`, `DataSet`, `DataArray`, `Peak`, `EISData`, `Status`, `CallbackData`, `CallbackDataEIS`. |
| `ps.fitting` | Equivalent-circuit fitting: `CircuitModel`, `FitResult`, `Parameters`. |
| `ps.stages`, `ps.MethodScript` | Scripted sequences. |
| `ps.corrosion`, `ps.energy` | Domain presets (corrosion, battery cycling). |
| `ps.exceptions` | `CommProtocolError`, `FileSystemException`, `MethodIncompatibleError`. Parameter errors are pydantic `ValidationError`. |
| `pypalmsens.lablink` | Network hub control — separate skill; needs the `lablink` extra. |

Docs index: <https://dev.palmsens.com/python/latest/_attachments/>
