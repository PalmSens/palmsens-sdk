# Support status

Each PyPalmSens release targets a specific Lablink server version. Compatibility is tracked below.

This page documents what is currently supported.

| PyPalmSens | Lablink server | Status |
|---|---|---|
| 2.4.0 | 1.2 | Supported |
| dev | 1.3 | In development |

Here _dev_ is the unreleased development build. The supported server range is checked at runtime by `pypalmsens.lablink.SUPPORTED`. [Instance.get_info][pypalmsens.lablink.Instance.get_info] warns when the Lablink server reports a version outside it.

!!! note "Lablink API not final"

    Lablink is under active development. Although the examples here should mostly hold up, method names and signatures may change in future versions. Keep an eye on the [changelog](../releases) and this page.

## Method mapper status

This table documents the status of the method mappers.
This layer translates PyPalmSens methods to serialization format that Lablink expects. Note that some methods are not yet (fully) implemented on the Lablink side.

| Method | Mapper completed | Notes |
|---|---|---|
| [ACVoltammetry][pypalmsens.ACVoltammetry] | Yes | `acv` |
| [ChronoAmperometry][pypalmsens.ChronoAmperometry] | Yes | `ca` |
| [ChronoCoulometry][pypalmsens.ChronoCoulometry] | Yes | `cc` |
| [ChronoPotentiometry][pypalmsens.ChronoPotentiometry] | Yes | `cp` |
| [CyclicVoltammetry][pypalmsens.CyclicVoltammetry] | Yes | `cv` |
| [DifferentialPulseVoltammetry][pypalmsens.DifferentialPulseVoltammetry] | Yes | `dpv` |
| [ElectrochemicalImpedanceSpectroscopy][pypalmsens.ElectrochemicalImpedanceSpectroscopy] | **Partial** | Base `eis` ok in Lablink. Time/Potential scans, and fixed frequency not implemented in Lablink (`scan_type`, `frequency_type`). See Table 2. |
| [FastAmperometry][pypalmsens.FastAmperometry] | Yes | `fam` |
| [GalvanostaticImpedanceSpectroscopy][pypalmsens.GalvanostaticImpedanceSpectroscopy] | **Partial** | Base `gis` ok in Lablink. Time/Potential scans, and fixed frequency not implemented in Lablink (`scan_type`, `frequency_type`). See Table 2. |
| [LinearSweepPotentiometry][pypalmsens.LinearSweepPotentiometry] | Yes | `lsp` |
| [LinearSweepVoltammetry][pypalmsens.LinearSweepVoltammetry] | Yes | `lsv` `lsv_aux` |
| [MethodScript][pypalmsens.MethodScript] | Yes | `ms` |
| [MultiplePulseAmperometry][pypalmsens.MultiplePulseAmperometry] | Yes | `mpad`. Untested, maybe ok. Gives "The Command Is Unsupported", because it is not supported by ES4 |
| [MultiStepAmperometry][pypalmsens.MultiStepAmperometry] | Yes | `ma` |
| [MultiStepPotentiometry][pypalmsens.MultiStepPotentiometry] | Yes | `mp` |
| [NormalPulseVoltammetry][pypalmsens.NormalPulseVoltammetry] | Yes | `npv` |
| [OpenCircuitPotentiometry][pypalmsens.OpenCircuitPotentiometry] | Yes | `ocp` |
| [PulsedAmperometricDetection][pypalmsens.PulsedAmperometricDetection] | Yes | `pad` |
| [SquareWaveVoltammetry][pypalmsens.SquareWaveVoltammetry] | Yes | `swv` |
| [StrippingChronoPotentiometry][pypalmsens.StrippingChronoPotentiometry] | **Partial** | `scp`. `potential_range` not yet supported by Lablink. Untested, because `scp` is not supported by ES4 |
| [FastCyclicVoltammetry][pypalmsens.FastCyclicVoltammetry] | **No** | Lablink does not yet support this method. |
| [FastImpedanceSpectroscopy][pypalmsens.FastImpedanceSpectroscopy] | **No** | Lablink does not yet support this method. |
| [FastGalvanostaticImpedanceSpectroscopy][pypalmsens.FastGalvanostaticImpedanceSpectroscopy] | **No** | Lablink does not yet support this method. |
| [MixedMode][pypalmsens.MixedMode] | **Partial** | Lablink does not yet support the `Impedance` stage. Other stages ok. |
| [Corrosion methods](../reference/corrosion/index.md) | **No** | Missing in Lablink. |

## Not yet supported by Lablink

These features are still pending support or missing in Lablink.

| Area | Missing / unsupported |
|---|---|
| Methods | - [FastCyclicVoltammetry][pypalmsens.FastCyclicVoltammetry]<br/>- [FastImpedanceSpectroscopy][pypalmsens.FastImpedanceSpectroscopy]<br/>- [FastGalvanostaticImpedanceSpectroscopy][pypalmsens.FastGalvanostaticImpedanceSpectroscopy]<br/>- Impedance stage in [MixedMode][pypalmsens.MixedMode] (other stages ok)<br/>- Corrosion methods |
| EIS / GEIS parameters | - `MaxEqTime`<br/>- scan types "Time scan" and "Potential scan"<br/>- frequency type "Fixed current" |
| Synchronization | - Hardware synchronization between channels |
| Settings | - Multiplexer<br/>- Bipot<br/>- Save to internal storage<br/>- Triggers<br/>- Data processing<br/>- Corrosion (Materials metadata)<br/>- Droplet detection<br/>- Notes support (unconfirmed) |

## Behaviour changes

### Mains frequency

Lablink does not support the setting the [mains/power frequency][pypalmsens.settings.General.power_frequency] on the method. Setting the mains frequency is now handled by the session via [InstrumentClaim.configure][pypalmsens.lablink.InstrumentClaim.configure].

## Lablink API endpoints

Base route: `api/v1`. The _Internal_ and _Python_ columns track the implementation status.

**Total: 67 endpoints.** All endpoints except `Auth` and `Home` require a JWT bearer token.

### Auth

Path: `/Auth` (anonymous)

| Method | Path | Action | Internal | PyPalmSens |
|---|---|---|---|---|
| POST | `/Auth/Register` | `Register` |  | 2.4.0 |
| POST | `/Auth/ApiKey`   | `ApiKey` |  | 2.4.0 |

### Home

Path: `/Home` (anonymous)

| Method | Path | Action | Internal | PyPalmSens |
|---|---|---|---|---|
| GET | `/Home/GetInfo` | `GetInfo` |  | 2.4.0 |
| GET | `/Home/GetConnectionType` | `GetConnectionType` | ✓ | n/a |
| GET | `/Home/DiscoverLablinkList` | `DiscoverLablinkList` | ✓ | n/a |

### DataSets

Path: /DataSets

| Method | Path | Action | Internal | PyPalmSens |
|---|---|---|---|---|
| GET | `/DataSets/{dataSetId:guid}/{dataValuesId:guid}` | `GetDataValues` (`FileStreamResult`, range processing enabled) |  | wip |

### Instruments

Path: `/Instruments`

| Method | Path | Action | Internal | PyPalmSens |
|---|---|---|---|---|
| GET | `/Instruments` | `Get` (all instruments) |  | 2.4.0 |
| POST | `/Instruments/State` | `GetInstrumentState` |  | todo |
| POST | `/Instruments/Claim` | `Claim` |  | 2.4.0 |
| POST | `/Instruments/ManualClaim` | `ForceClaim` |  | 2.4.0 |
| POST | `/Instruments/Unclaim` | `Unclaim` |  | 2.4.0 |
| POST | `/Instruments/StartMeasurement` | `Start` |  | 2.4.0 |
| POST | `/Instruments/SkipPreMeasurementStage` | `SkipPreMeasurementStage` |  | 2.4.0 |
| POST | `/Instruments/PauseMeasurement` | `Pause` |  | 2.4.0 |
| POST | `/Instruments/ResumeMeasurement` | `Resume` |  | 2.4.0 |
| POST | `/Instruments/AbortMeasurement` | `Abort` |  | 2.4.0 |
| POST | `/Instruments/SetCustomName` | `SetCustomName` | ✓ |  |
| POST | `/Instruments/ConfigureInstrument` | `ConfigureInstrument` |  | partial |
| POST | `/Instruments/SendWorkflow` | `SendWorkflow` |  | later ([#549](https://github.com/PalmSens/palmsens-sdk/issues/549)) |
| POST | `/Instruments/Configuration` | `GetConfiguration` |  | todo |
| POST | `/Instruments/Instrument2Configuration` | `GetInstrument2Configuration` | ✓ | n/a |

### Instrument

Path: `/Instrument` (single instrument)

| Method | Path | Action | Internal | PyPalmSens |
|---|---|---|---|---|
| GET | `/Instrument/{serial}/GetSignalRUrl` | `GetSignalRUrl` | ✓ | not used |
| GET | `/Instrument/{serial}/Capabilities` | `GetCapabilities` | ✓ | not final |
| GET | `/Instrument/{serial}/Configuration` | `GetConfiguration` |  | not final |
| GET | `/Instrument/{serial}/Instrument2Configuration` | `GetInstrument2Configuration` | ✓ | n/a |
| GET | `/Instrument/{serial}/CurrentMeasurement` | `CurrentMeasurement` |  | 2.4.0 |
| GET | `/Instrument/{serial}/State` | `GetInstrumentState` |  | not final |
| POST | `/Instrument/{serial}/Claim` | `Claim` |  | 2.4.0 |
| POST | `/Instrument/{serial}/ManualClaim` | `ManualClaim` |  | 2.4.0 |
| POST | `/Instrument/{serial}/Unclaim` | `Unclaim` |  | 2.4.0 |
| POST | `/Instrument/{serial}/SetCellMode` | `SetCellMode` |  | 2.4.0 |
| POST | `/Instrument/{serial}/SetCellState` | `SetCellSate` (sic in code) |  | 2.4.0 |
| POST | `/Instrument/{serial}/StartMeasurement` | `StartMeasurement` |  | 2.4.0 |
| POST | `/Instrument/{serial}/SkipPreMeasurementStage` | `SkipPretreatment` |  | 2.4.0 |
| POST | `/Instrument/{serial}/PauseMeasurement` | `Pause` |  | 2.4.0 |
| POST | `/Instrument/{serial}/ResumeMeasurement` | `Resume` |  | 2.4.0 |
| POST | `/Instrument/{serial}/AbortMeasurement` | `Abort` |  | 2.4.0 |
| POST | `/Instrument/{serial}/SetCustomName` | `SetCustomName` |  | 2.4.0 |
| POST | `/Instrument/{serial}/ConfigureInstrument` | `ConfigureInstrument` |  | partial |
| POST | `/Instrument/{serial}/SendWorkflow` | `SendScript` |  | later ([#549](https://github.com/PalmSens/palmsens-sdk/issues/549)) |
| GET | `/Instrument/{serial}/CurrentWorkflow` | `CurrentWorkflow` |  | later ([#549](https://github.com/PalmSens/palmsens-sdk/issues/549)) |

### Instrument

Path: `/Instrument` (manual control)

| Method | Path | Action | Internal | PyPalmSens |
|---|---|---|---|---|
| POST | `/Instrument/{serial}/SetCurrentRange` | `SetCurrentRangeAsync` |  | 2.4.0 |
| POST | `/Instrument/{serial}/SetPotentialRange` | `SetPotentialRangeAsync` |  | 2.4.0 |
| POST | `/Instrument/{serial}/SetCurrent` | `SetCurrentAsync` |  | 2.4.0 |
| POST | `/Instrument/{serial}/SetPotential` | `SetPotentialAsync` |  | 2.4.0 |
| POST | `/Instrument/{serial}/SetBiPotState` | `SetBiPotStateAsync` |  | 2.4.0 |
| POST | `/Instrument/{serial}/SetBiPotCurrentRange` | `SetBiPotCurrentRangeAsync` |  | 2.4.0 |
| POST | `/Instrument/{serial}/SetBiPotMode` | `SetBiPotModeAsync` |  | 2.4.0 |
| POST | `/Instrument/{serial}/SetBiPotPotential` | `SetBiPotPotentialAsync` |  | 2.4.0 |

### Measurements

Path: /Measurements

| Method | Path | Action | Internal | PyPalmSens |
|---|---|---|---|---|
| GET | `/Measurements` | `Get` (list) |  | 2.4.0 |
| GET | `/Measurements/{id:guid}` | `Get` (single) |  | 2.4.0 |
| POST | `/Measurements/Upload/Start` | `StartMeasurementUpload` | ✓ | n/a |
| POST | `/Measurements/{measurementId:guid}/Upload/{dataValuesId:guid}` | `UploadDataValuesStream` (raw body stream, no form binding) | ✓ | n/a |
| POST | `/Measurements/{measurementId:guid}/Upload/Finish` | `FinishMeasurementUpload` | ✓ | n/a |
| POST | `/Measurements/{measurementId:guid}/Upload/Abort` | `AbortMeasurementUpload` | ✓ | n/a |
| DELETE | `/Measurements/{measurementId:guid}/Delete` | `DeleteMeasurement` |  | 2.4.0 |
| DELETE | `/Measurements/BatchDelete` | `DeleteMultipleMeasurements` (JSON body of GUIDs) |  | 2.4.0 |

### Methods

Path: `/Methods`

| Method | Path | Action | Internal | PyPalmSens |
|---|---|---|---|---|
| GET | `/Methods` | `Get` (list) |  | not planned |
| GET | `/Methods/{id}` | `Get` (single) |  | not planned |
| POST | `/Methods/Upload` | `Upload` |  | not planned |
| DELETE | `/Methods/{id}` | `Delete` |  | not planned |
| DELETE | `/Methods` | `DeleteMultiple` (JSON body of GUIDs) |  | not planned |

### Update

Path: /Update

| Method | Path | Action | Internal | PyPalmSens |
|---|---|---|---|---|
| POST | `/Update/ApplyUpdatePackage` | `ApplyUpdatePackage` (`IFormFile`, 2 GB body limit, 10 min timeout) | ✓ | n/a |

### Users

Path: `/Users`

| Method | Path | Action | Internal | PyPalmSens |
|---|---|---|---|---|
| GET | `/Users` | `Get` |  | 2.4.0 |
| DELETE | `/Users/{userId}` | `Delete` |  | 2.4.0 |

### Workflows

Path: /Workflows

| Method | Path | Action | Internal | PyPalmSens |
|---|---|---|---|---|
| POST | `/Workflows/Start` | `StartWorkflows` |  | later ([#549](https://github.com/PalmSens/palmsens-sdk/issues/549)) |
| POST | `/Workflows/{serial}/Abort` | `AbortWorkflow` |  | later ([#549](https://github.com/PalmSens/palmsens-sdk/issues/549)) |

## SignalR events

Status of the events the Lablink SignalR hub can push to clients. See [events](events.md) for details.

Instrument events arrive on a `/hub?instrumentId=<serial>` connection, general events on the plain `/hub` connection. Some events exist on both.

Accessing SignalR events requires a JWT bearer token.

### Instrument connection

On `/hub?instrumentId=<serial>`.

| Event | Supported | Notes |
|---|---|---|
| `ReceiveMeasurementStarted` | **Yes** | |
| `ReceiveMeasurementFinished` | **Yes** | |
| `ReceiveMeasurementAborted` | **Yes** | |
| `ReceiveMeasurementPaused` | **Yes** | |
| `ReceiveMeasurementStage` | **Yes** | |
| `ReceiveOCPDetermined` | **Yes** | |
| `ReceiveDataSetStarted` | **Yes** | |
| `ReceiveDataSetFinished` | **Yes** | |
| `ReceiveData` | **Yes** | |
| `ReceiveNotification` | **Yes** | |
| `ReceiveCellState` | No | ui-only |
| `ReceiveCellMode` | No | ui-only |
| `ReceiveCurrent` | No | ui-only |
| `ReceiveBiPotCurrent` | No | ui-only |
| `ReceivePotential` | No | ui-only |
| `ReceiveConfiguration` | No | |
| `ReceiveMeasurementRejectedDueToSize` | No | |
| `RefreshInstruments` | No | |
| `ReceiveWorkflowStarted` | No | later ([#549](https://github.com/PalmSens/palmsens-sdk/issues/549)) |
| `ReceiveWorkflowFinished` | No | later ([#549](https://github.com/PalmSens/palmsens-sdk/issues/549)) |
| `ReceiveWorkflowCommandStarted` | No | later ([#549](https://github.com/PalmSens/palmsens-sdk/issues/549)) |
| `ReceiveWorkflowCommandFinished` | No | later ([#549](https://github.com/PalmSens/palmsens-sdk/issues/549)) |
| `ReceiveIrCompensationDetermined` | No | ui-only |
| `ReceiveEisTimeDomainData` | No | raw eis records |
| `ReceiveEisUnprocessedTimeDomainData` | No | raw eis records |
| `ReceiveInputRead` | No | internal, testing only |
| `ReceiveOutputWritten` | No | internal, testing only |
| `ReceiveCommandSent` | No | internal, testing only |
| `ReceiveResponseReceived` | No | internal, testing only |

### General connection

On `/hub`.

| Event | Supported | Notes |
|---|---|---|
| `ReceiveInstrumentAdded` | **Yes** | |
| `ReceiveInstrumentRemoved` | **Yes** | |
| `ReceiveMeasurementStarted` | **Yes** | with instrument serial |
| `ReceiveMeasurementFinished` | **Yes** | with instrument serial |
| `ReceiveNotification` | **Yes** | |
| `ReceiveWorkflowStarted` | No | later ([#549](https://github.com/PalmSens/palmsens-sdk/issues/549)) |
| `ReceiveWorkflowFinished` | No | later ([#549](https://github.com/PalmSens/palmsens-sdk/issues/549)) |
| `ReceiveMethodsChanged` | No | |
| `ReceiveInstrumentIsInErrorState` | No | |
| `ReceiveInstrumentNameChanged` | No | |
| `ReceiveLablinkNameChanged` | No | |
| `ReceiveEndpointUserUpdate` | No | |
