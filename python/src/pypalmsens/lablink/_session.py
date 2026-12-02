"""Submodule for managing sessions on a Lablink instance.

Use [Session][] for an authenticated connection to a Lablink
instance. Use [InstrumentClaimBatch][] to group several instrument claims so
they can be released together.

"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any, Self

import numpy as np
import xarray as xr

from ..types import MethodTypeCompatible
from ._client import HttpClient
from ._data import _camel_to_snake, build_attrs
from ._instrument import Instrument, InstrumentClaim, InstrumentClaimBatch
from ._measurement import Measurement, MeasurementJob
from .models import LablinkInfo
from .models._method_mapper import to_payload
from .models._public import MeasurementInfo, UserInfo
from .models._wire import (
    EmptyProperty,
    MeasurementListResult,
    MeasurementResult,
    SendWorkflowCommand,
    SimpleInstrumentsCommand,
)


def _decode_range(pairs: np.ndarray) -> np.ndarray:
    """(mantissa, exponent) int32 pairs -> physical value: (500, -3) -> 0.5."""
    return pairs[:, 0].astype(np.float64) * np.power(10.0, pairs[:, 1].astype(np.int64))


FLOAT64_SIGNALS = {
    'AppliedPotential',
    'MeasuredPotential',
    'AppliedCurrent',
    'MeasuredCurrent',
    'AuxiliaryPotential',
    'ReverseCurrent',
    'ForwardCurrent',
    'Charge',
    'Frequency',
    'ACPotential',
    'ACCurrent',
    'ImpedanceMagnitude',
    'ImpedanceReal',
    'ImpedanceImaginary',
    'ImpedancePhase',
    'AdmittanceMagnitude',
    'AdmittanceReal',
    'AdmittanceImaginary',
    'CapacitanceReal',
    'CapacitanceImaginary',
    'CapacitanceSeries',
}
STATUS_SIGNALS = {
    'TimingStatus',
    'CurrentReadingStatus',
    'PotentialReadingStatus',
    'ForwardCurrentReadingStatus',
    'ReverseCurrentReadingStatus',
}
INDEX_SIGNALS = {'Index', 'CycleIndex', 'LevelIndex'}
RANGE_SIGNALS = {'CurrentRange': 'A', 'PotentialRange': 'V'}


def _timing_status() -> dict[str, Any]:
    return {
        'units': '1',
        'long_name': 'timing status',
        'flag_values': [0, 1, 2],
        'flag_meanings': 'Unknown OK OverStep',
        'comment': 'integer flag, applies to all current/potential readings',
    }


def _reading_status(key: str) -> dict[str, Any]:
    key = key.replace('_', ' ')
    return {
        'units': '1',
        'long_name': f'{key} reading status',
        'flag_values': [0, 1, 2, 4],
        'flag_meanings': 'OK Overload Underload OverloadWarning',
        'comment': 'integer flag',
    }


SIGNAL_METADATA: dict[str, dict[str, str]] = {
    # Ranges
    'CurrentRange': {
        'units': 'A',
        'long_name': 'WE1 current range',
        'comment': 'range in effect for the WE1 current measurement',
    },
    'PotentialRange': {
        'units': 'V',
        'long_name': 'WE1 potential range',
        'comment': 'range in effect for the WE1 potential measurement',
    },
    'WE2CurrentRange': {
        'units': 'A',
        'long_name': 'WE2 current range',
        'comment': 'range in effect for the WE2 (bipot) current measurement',
    },
    # WE1: applied / measured
    'AppliedPotential': {
        'units': 'V',
        'long_name': 'applied potential at WE1',
        'comment': 'WE1 vs RE',
    },
    'MeasuredPotential': {
        'units': 'V',
        'long_name': 'measured potential at WE1',
        'ancillary_variables': 'potential_range potential_reading_flag timing_flag',
        'comment': 'WE1 vs RE',
    },
    'MeasuredWECEPotential': {
        'units': 'V',
        'long_name': 'measured cell potential',
        'comment': 'WE1 vs CE, full cell',
    },
    'AppliedCurrent': {
        'units': 'A',
        'long_name': 'applied current at WE1',
        'comment': 'galvanostatic; not available with multiple WEs',
    },
    'MeasuredCurrent': {
        'units': 'A',
        'long_name': 'measured current at WE1',
        'ancillary_variables': 'current_range current_reading_flag timing_flag',
        'comment': 'for SWV/DPV this is the difference current',
    },
    'ForwardCurrent': {
        'units': 'A',
        'long_name': 'forward-pulse current at WE1',
        'ancillary_variables': 'forward_current_reading_flag timing_flag',
    },
    'ReverseCurrent': {
        'units': 'A',
        'long_name': 'reverse-pulse current at WE1',
        'ancillary_variables': 'reverse_current_reading_flag timing_flag',
    },
    'AuxiliaryPotential': {
        'units': 'V',
        'long_name': 'auxiliary potential',
        'comment': 'potential at the auxiliary (second) analog input',
    },
    # WE2 (bipot)
    'AppliedWE2Potential': {
        'units': 'V',
        'long_name': 'applied potential at WE2',
        'comment': 'WE2 vs RE',
    },
    'MeasuredWE2Current': {
        'units': 'A',
        'long_name': 'measured current at WE2',
        'ancillary_variables': 'we2_current_range we2_current_reading_flag timing_flag',
        'comment': 'bipot electrode',
    },
    'ForwardWE2Current': {
        'units': 'A',
        'long_name': 'forward-pulse current at WE2',
        'ancillary_variables': 'forward_we2_current_reading_flag timing_flag',
    },
    'ReverseWE2Current': {
        'units': 'A',
        'long_name': 'reverse-pulse current at WE2',
        'ancillary_variables': 'reverse_we2_current_reading_flag timing_flag',
    },
    'ACWE2Current': {
        'units': 'A',
        'long_name': 'AC current at WE2',
        'comment': 'EIS, bipot',
    },
    'DCWE2Current': {
        'units': 'A',
        'long_name': 'DC current at WE2',
        'comment': 'EIS, bipot',
    },
    # nexus-only cell potentials
    'ACWECEPotential': {
        'units': 'V',
        'long_name': 'AC full-cell potential',
        'comment': 'WE1 vs CE',
    },
    'DCWECEPotential': {
        'units': 'V',
        'long_name': 'DC full-cell potential',
        'comment': 'WE1 vs CE',
    },
    'ACRECEPotential': {
        'units': 'V',
        'long_name': 'AC half-cell potential',
        'comment': 'RE vs CE',
    },
    'DCRECEPotential': {
        'units': 'V',
        'long_name': 'DC half-cell potential',
        'comment': 'RE vs CE',
    },
    # charge
    'Charge': {
        'units': 'C',
        'long_name': 'charge',
        'comment': 'charge passed during the current step or segment',
    },
    'AccumulatedCharge': {
        'units': 'C',
        'long_name': 'accumulated charge',
        'comment': 'since the start of the measurement',
    },
    'ChargeCapacity': {
        'units': 'C',
        'long_name': 'charge capacity',
        'comment': 'of the current cycle',
    },
    'DischargeCapacity': {
        'units': 'C',
        'long_name': 'discharge capacity',
        'comment': 'of the current cycle',
    },
    # AC / EIS signals
    'Frequency': {
        'units': 'Hz',
        'long_name': 'frequency',
    },
    'ACPotential': {
        'units': 'V',
        'long_name': 'AC excitation potential',
        'comment': 'applied, RMS amplitude',
    },
    'ACCurrent': {
        'units': 'A',
        'long_name': 'AC excitation current',
        'comment': 'applied, RMS amplitude',
    },
    # EIS responses
    'ImpedanceMagnitude': {
        'units': 'ohm',
        'long_name': 'impedance magnitude',
        'comment': '|Z|',
    },
    'ImpedanceReal': {
        'units': 'ohm',
        'long_name': 'real impedance',
        'comment': "Z'",
    },
    'ImpedanceImaginary': {
        'units': 'ohm',
        'long_name': 'imaginary impedance',
        'comment': "Z'', check sign convention before plotting -Z''",
    },
    'ImpedancePhase': {
        'units': 'degree',
        'long_name': 'impedance phase',
        'comment': 'phase angle of Z',
    },
    'AdmittanceMagnitude': {
        'units': 'S',
        'long_name': 'admittance magnitude',
        'comment': '|Y|',
    },
    'AdmittanceReal': {
        'units': 'S',
        'long_name': 'real admittance',
        'comment': "Y'",
    },
    'AdmittanceImaginary': {
        'units': 'S',
        'long_name': 'imaginary admittance',
        'comment': "Y''",
    },
    'CapacitanceReal': {'units': 'F', 'long_name': 'real capacitance'},
    'CapacitanceImaginary': {'units': 'F', 'long_name': 'imaginary capacitance'},
    'CapacitanceSeries': {
        'units': 'F',
        'long_name': 'series capacitance',
        'comment': 'series RC model',
    },
    # derivatives / technique-specific
    'ScpValue': {
        'units': 's/V',
        'long_name': 'dt/dE',
        'comment': 'inverse derivative of potential, stripping chronopotentiometry',
    },
    'dEdt': {
        'units': 'V/s',
        'long_name': 'dE/dt',
    },
    # efficiencies
    'CoulombicEfficiency': {
        'units': '%',
        'long_name': 'coulombic efficiency',
    },
    'EnergyEfficiency': {
        'units': '%',
        'long_name': 'energy efficiency',
    },
    'VoltageEfficiency': {
        'units': '%',
        'long_name': 'voltage efficiency',
    },
    # custom
    'Temperature': {
        'units': 'degC',
        'long_name': 'cell temperature',
        'comment': 'measured',
    },
    # status
    'TimingStatus': _timing_status(),
    'CurrentReadingStatus': _reading_status('current'),
    'PotentialReadingStatus': _reading_status('potential'),
    'ForwardCurrentReadingStatus': _reading_status('forward_current'),
    'ReverseCurrentReadingStatus': _reading_status('reverse_current'),
    'WE2CurrentReadingStatus': _reading_status('we2_current'),
    'ForwardWE2CurrentReadingStatus': _reading_status('forward_we2_current'),
    'ReverseWE2CurrentReadingStatus': _reading_status('reverse_we2_current'),
    # index
    'CycleIndex': {'units': '1', 'long_name': 'cycle'},
    'Index': {'units': '1', 'long_name': 'sample index'},
    'LevelIndex': {'units': '1', 'long_name': 'step level'},
    'ScanIndex': {'units': '1', 'long_name': 'scan'},
    'StageIndex': {'units': '1', 'long_name': 'stage'},
    # time
    'Timestamp': {
        'units': 's',
        'long_name': 'elapsed time',
        'comment': 'relative to the start of the measurement',
    },
}

ARRAY_NAMES = {
    'Timestamp': 'time_rel',
    # flags
    'TimingStatus': 'timing_flag',
    'CurrentReadingStatus': 'current_reading_flag',
    'PotentialReadingStatus': 'potential_reading_flag',
    'WE2CurrentReadingStatus': 'we2_current_reading_flag',
    'ForwardCurrentReadingStatus': 'forward_current_reading_flag',
    'ReverseCurrentReadingStatus': 'reverse_current_reading_flag',
    'ForwardWE2CurrentReadingStatus': 'forward_we2_current_reading_flag',
    'ReverseWE2CurrentReadingStatus': 'reverse_we2_current_reading_flag',
    # fails _camel_to_snake
    'dEdt': 'dedt',
    'ACCurrent': 'ac_current',
    'ACPotential': 'ac_potential',
    'ACWE2Current': 'ac_we2_current',
    'DCWE2Current': 'dc_we2_current',
    'ACWECEPotential': 'ac_we_ce_potential',
    'DCWECEPotential': 'dc_we_ce_potential',
    'ACRECEPotential': 'ac_re_ce_potential',
    'DCRECEPotential': 'dc_re_ce_potential',
    'MeasuredWECEPotential': 'cell_potential',
}


@dataclass(frozen=True)
class Axis:
    # dimension to promote to
    dim: str
    # variable holding it
    source: str | None = None
    # outer dims, outermost first
    extra_dims: tuple[str, ...] = ()
    # ascending rewrite needed
    sort: bool = False


AXIS_POLICY: dict[str, Axis] = {
    # sweep: potential is monotonic, promote directly
    'LSV': Axis('potential', 'applied_potential'),
    'DPV': Axis('potential', 'applied_potential'),
    'SWV': Axis('potential', 'applied_potential'),
    'NPV': Axis('potential', 'applied_potential'),
    'ACV': Axis('potential', 'applied_potential'),
    # sweep: current
    'LSP': Axis('current', 'applied_current'),
    # time
    'AD': Axis('time_rel', 'time_rel'),
    'FAM': Axis('time_rel', 'time_rel'),
    'POT': Axis('time_rel', 'time_rel'),
    'OCP': Axis('time_rel', 'time_rel'),
    'SCP': Axis('time_rel', 'time_rel'),
    'CC': Axis('time_rel', 'time_rel'),
    'PAD': Axis('time_rel', 'time_rel'),
    'MPAD': Axis('time_rel', 'time_rel'),
    'MA': Axis('time_rel', 'time_rel', extra_dims=()),
    'MP': Axis('time_rel', 'time_rel'),
    'MM': Axis('time_rel', 'time_rel'),
    # frequency
    'EIS': Axis('frequency', 'frequency', sort=True),
    'GIS': Axis('frequency', 'frequency', sort=True),
    'FIS': Axis('frequency', 'frequency', sort=True),
    'FGIS': Axis('frequency', 'frequency', sort=True),
    # monotonicity fails: keep point, attach coordinate only
    'CV': Axis('point', 'applied_potential'),
    'FCV': Axis('point', 'applied_potential'),
    'MS': Axis('point', 'point'),
}


def _is_monotonic(v) -> bool:
    d = np.diff(v.astype(float))
    return bool((d > 0).all() or (d < 0).all())


def promote(ds: xr.Dataset, technique_id: str) -> xr.Dataset:
    """Attach the physical axis as a coordinate and, where legal, a dimension."""
    policy = AXIS_POLICY.get(technique_id)
    if policy is None:
        return ds

    src = policy.source
    if src in ds.data_vars:
        # promote column to coord
        ds = ds.assign_coords({src: ds[src]})

    # coordinate-only technique
    if policy.dim == 'point' or (src not in ds.coords) or (not _is_monotonic(ds[src].values)):
        return ds

    ds = ds.swap_dims({'point': src})
    return ds.sortby(src) if policy.sort else ds


class Session:
    """
    A session managing a connection to a Lablink instance.

    Use [Session.list_instruments][] to list instruments,
    [Session.claim][] to claim them, and
    [Session.start_measurement][] to run measurements.

    Parameters
    ----------
    host : str
        Base URL of the Lablink instance (e.g. 'lablink.example.com').
    token : str
        Token used to authenticate API calls.
    port : int, optional
        Port for the API server, defaults to 5000.
    """

    def __init__(
        self,
        host: str,
        token: str,
        port: int = 5000,
    ):
        self._init(HttpClient(f'{host}:{port}/api/v1', token=token))

    @classmethod
    def _from_http(cls, http: HttpClient) -> Self:
        obj = cls.__new__(cls)
        obj._init(http)
        return obj

    def _init(self, http: HttpClient) -> None:
        self._http = http
        self._info: LablinkInfo | None = None
        self._instruments: list[Instrument] = []
        self._instrument_info: dict[str, dict[str, Any]] = {}

    def __repr__(self) -> str:
        return f'{type(self).__name__}(host={self._http._client.base_url.host!r}, port={self._http._client.base_url.port})'

    @property
    def info(self) -> LablinkInfo | None:
        """Last fetched metadata, or `None` if not yet fetched.

        Use [get_info][] to (re)populate this.
        """
        return self._info

    async def get_info(self) -> LablinkInfo:
        """Fetch metadata for this instance."""
        data = await self._http.get('/Home/GetInfo')
        self._info = LablinkInfo.from_wire(data.json())
        return self._info

    @property
    def instrument_info(self) -> dict[str, dict[str, Any]]:
        """The instrument info from the most recent [get_instrument_info][] call.

        May be stale or empty. Use [list_instruments][] or
        [get_instrument_info][] to update the cache.
        """
        return self._instrument_info

    @property
    def instruments(self) -> list[Instrument]:
        """The instruments from the most recent [list_instruments][] call.

        May be stale or empty. Use [list_instruments][] or
        [get_instrument_info][] update the cache.
        """
        return self._instruments

    async def _get_instruments(self):
        """Helper function to get instrument data and populate caches."""
        data = await self._http.get('/Instruments')
        self._instrument_info = {info['Serial']['Serial']: info for info in data.json()}
        self._instruments = [
            Instrument(serial=serial, session=self) for serial in self._instrument_info
        ]

    async def get_instrument_info(self) -> dict[str, dict[str, Any]]:
        """Get info dictionary for currently attached instruments.

        Refreshes the [instrument_info][] dictionary and caches it in-place.

        Returns
        -------
        dict[str, dict[str, Any]]
            A mapping from serial number to instrument info for each currently
            attached instrument.
        """
        await self._get_instruments()
        return self._instrument_info

    async def list_instruments(self) -> list[Instrument]:
        """List currently attached instruments.

        Refreshes the [instruments][] list.

        Returns
        -------
        list of Instrument
            A list of currently attached instruments.
        """
        await self._get_instruments()
        return self._instruments

    async def claim(
        self, instruments: Sequence[Instrument], *, auto_release: bool = False
    ) -> InstrumentClaimBatch:
        """Claim multiple instruments.

        The claim is held until you release it, or until the enclosing
        `async with` block exits.

        Parameters
        ----------
        instruments : Sequence[Instrument]
            The instruments to claim.
        auto_release : bool, optional
            If True, the server releases the claims after measurement ends.

        Returns
        -------
        claims : ClaimBatch
            A batch containing the instrument claims.
        """
        method = 'Claim' if auto_release else 'ManualClaim'

        props = {instrument.serial_number: EmptyProperty() for instrument in instruments}
        payload = SimpleInstrumentsCommand(
            InstrumentProperties=props, AllInstrumentsMustSucceed=True
        )

        await self._http.post(f'/Instruments/{method}', json=payload.model_dump())

        claims = [InstrumentClaim(instrument.serial_number, self) for instrument in instruments]
        return InstrumentClaimBatch(claims)

    async def release(self, instruments: Sequence[InstrumentClaim]) -> None:
        """Release the given instruments back to Lablink.

        Parameters
        ----------
        instruments : Sequence[InstrumentClaim]
            Claimed instruments to release.
        """
        props = {instrument.serial_number: EmptyProperty() for instrument in instruments}
        payload = SimpleInstrumentsCommand(
            InstrumentProperties=props, AllInstrumentsMustSucceed=True
        )

        await self._http.post('/Instruments/UnClaim', json=payload.model_dump())

    async def list_measurements(self) -> list[Measurement]:
        """List all measurements.

        Returns
        -------
        list of MeasurementRef
            A list of measurement references.
        """
        data = await self._http.get('/Measurements')
        refs = [MeasurementListResult.model_validate(item) for item in data.json()]
        return [Measurement(str(ref.Id), session=self) for ref in refs]

    async def _get_measurement_info(self, ref: Measurement | str) -> MeasurementResult:
        if isinstance(ref, Measurement):
            guid = ref.guid
        else:
            guid = ref

        response = await self._http.get(f'/Measurements/{guid}')
        return MeasurementResult.model_validate(response.json())

    async def get_measurement_info(self, ref: Measurement | str) -> MeasurementInfo:
        """Fetch measurement metadata by its reference ID.

        Parameters
        ----------
        ref : Measurement | str
            The measurement to fetch by its string ID.

        Returns
        -------
        MeasurementInfo
            The measurement meatadata.
        """
        raw_info = await self._get_measurement_info(ref)
        return MeasurementInfo.from_dto(raw_info)

    async def get_measurement_data(self, ref: Measurement | str) -> xr.Dataset | xr.DataTree:
        """Fetch a specific measurement by its reference ID.

        Parameters
        ----------
        measurement : MeasurementRef | str
            The measurement to fetch. Can be a MeasurementRef or its string ID.

        Returns
        -------
        xr.Dataset | xr.DataTree
            The parsed measurement data as an xarray object.
        """
        import numpy as np

        raw_info = await self._get_measurement_info(ref)
        root_attrs = build_attrs(raw_info)
        technique_id = root_attrs['measurement.type']

        datasets = []

        self._datasets = []
        self._dataarrays = []

        for raw_dataset in raw_info.RawDataSets:
            self._datasets.append(raw_dataset)

            n_points = raw_dataset.PointCount
            dataset_id = str(raw_dataset.DataSetId)

            dataset_attrs: dict[str, Any] = {
                'dataset.id': dataset_id,
                'dataset.n_points': n_points,
            }

            data_vars = {}

            for raw_array in raw_dataset.DataArrays:
                self._dataarrays.append(raw_array)

                array_type = raw_array.DataValueType.name
                values_id = raw_array.DataValuesId

                response = await self._http.get(f'DataSets/{dataset_id}/{values_id}')
                raw = response.content

                array_attrs = SIGNAL_METADATA.get(array_type, {})
                name = ARRAY_NAMES.get(array_type, _camel_to_snake(array_type))

                if array_type in RANGE_SIGNALS:
                    pairs = np.frombuffer(raw, dtype='<i4').reshape(-1, 2)
                    data = _decode_range(pairs)  # A for CurrentRange, V for PotentialRange

                elif array_type in FLOAT64_SIGNALS:
                    data = np.frombuffer(raw, dtype='<f8')  # explicit LE, not native '=f8'

                elif array_type in STATUS_SIGNALS:
                    data = np.frombuffer(raw, dtype='i1')

                elif array_type in INDEX_SIGNALS:
                    data = np.frombuffer(raw, dtype='<i4')

                elif array_type == 'Timestamp':
                    data = np.frombuffer(raw, dtype='<i8') * 1e-7

                else:
                    print(f'Unknown data type: {array_type=}')
                    print('  len:', len(response.content))
                    print('  hex:', response.content[:32].hex())
                    continue

                data_vars[name] = ('point', data, array_attrs)

            ds = xr.Dataset(
                data_vars=data_vars,
                coords={'point': np.arange(n_points)},
                attrs=dataset_attrs,
            )
            ds = promote(ds, technique_id=technique_id)

            datasets.append(ds)

        if len(datasets) > 1:
            dt = xr.DataTree.from_dict({f'dataset_{i}': ds for i, ds in enumerate(datasets)})
            dt.attrs.update(root_attrs)
            return dt
        else:
            [ds] = datasets
            ds.attrs.update(root_attrs)
            return ds

    async def start_measurement(
        self, instruments: Sequence[InstrumentClaim], *, method: MethodTypeCompatible
    ) -> list[MeasurementJob]:
        """Start a measurement on each of the claimed instruments.

        Parameters
        ----------
        instruments : Sequence[InstrumentClaim]
            Instruments (claimed) to start measuremeents on.
        method : MethodTypeCompatible
            The measurement method to apply.

        Returns
        -------
        list[MeasurementJob]
            One job per instrument, each with an associated MeasurementJob.
        """
        payload = {
            **to_payload(method),
            'AllInstrumentsMustSucceed': True,
            'InstrumentProperties': {
                instrument.serial_number: {} for instrument in instruments
            },
        }

        response = await self._http.post('/Instruments/StartMeasurement', json=payload)

        jobs = []
        claims = {claim.serial_number: claim for claim in instruments}

        for data in response.json():
            guid = data['result']
            serial = data['serial']
            claim = claims[serial]
            jobs.append(MeasurementJob(guid=guid, claim=claim))

        return jobs

    async def skip_pre_measurement_stage(self, jobs: Sequence[MeasurementJob]) -> None:
        """Skip the pre-measurement stage on the given measurement jobs.

        Parameters
        ----------
        jobs : Sequence[MeasurementJob]
            The running measurements to skip the pre-stage of.
        """
        payload = {
            'AllInstrumentsMustSucceed': True,
            'InstrumentProperties': {job.serial_number: {} for job in jobs},
        }

        await self._http.post('/Instrument/SkipPreMeasurementStage', json=payload)

    async def pause_measurement(self, jobs: Sequence[MeasurementJob]) -> None:
        """Pause running measurements on the given jobs.

        Parameters
        ----------
        jobs : Sequence[MeasurementJob]
            The measurement jobs to pause.
        """
        payload = {
            'AllInstrumentsMustSucceed': True,
            'InstrumentProperties': {job.serial_number: {} for job in jobs},
        }

        await self._http.post('/Instrument/PauseMeasurement', json=payload)

    async def resume_measurement(self, jobs: Sequence[MeasurementJob]) -> None:
        """Resume a measurement that was previously paused.

        Parameters
        ----------
        jobs : Sequence[MeasurementJob]
            The measurement jobs to resume.
        """
        payload = {
            'AllInstrumentsMustSucceed': True,
            'InstrumentProperties': {job.serial_number: {} for job in jobs},
        }

        await self._http.post('/Instrument/ResumeMeasurement', json=payload)

    async def abort_measurement(self, jobs: Sequence[MeasurementJob]) -> None:
        """Abort a running measurement and cancel job.

        Parameters
        ----------
        jobs : Sequence[MeasurementJob]
            The measurement to abort.
        """
        payload = {
            'AllInstrumentsMustSucceed': True,
            'InstrumentProperties': {job.serial_number: {} for job in jobs},
        }

        await self._http.post('/Instrument/AbortMeasurement', json=payload)

    async def start_workflow(
        self, instruments: Sequence[InstrumentClaim], *, workflow: str
    ) -> None:
        """Start a workflow on the given instruments.

        Parameters
        ----------
        instruments : Sequence[InstrumentClaim]
            The claimed instruments that will run the workflow.
        workflow : str
            Name of the workflow to start.
        """
        data = {
            'AllInstrumentsMustSucceed': True,
            'InstrumentProperties': {
                instrument.serial_number: workflow for instrument in instruments
            },
        }
        payload = SendWorkflowCommand.model_validate(data).model_dump()
        await self._http.post('/Instrument/SendScript', json=payload)

    async def list_users(self) -> list[UserInfo]:
        """Get list of users.

        Returns
        -------
        users : list[UserInfo]
            List of user info
        """
        data = await self._http.get('/Users')
        return [UserInfo.from_wire(item) for item in data.json()]

    async def delete_user(self, user: UserInfo | str) -> None:
        """Delete a user by their identifier.

        Users are deleted using their unique identifier (GUID),
        either using the `guid` attribute from the `UserInfo` instance or
        directly as a string.

        Parameters
        ----------
        user: UserInfo | str
            The identifier for the user to delete. This can be either an instance
            of UserInfo, or a GUID string.
        """
        if isinstance(user, UserInfo):
            guid = user.guid
        else:
            guid = user

        await self._http.delete(f'/Users/{guid}')

    async def delete_measurements(self, measurements: list[Measurement | str]) -> None:
        """Delete measurement data from Lablink.

        Measurements are deleted by their unique identifier (GUID),
        either using the `guid` attribute from the `Measurement` instance or
        directly as a string.

        Parameters
        ----------
        measurements : list[Measurement | str]
            A list of measurements to delete. Each item in the list can be
            either an instance of `Measurement` or a GUID string.
        """
        payload = [
            item.guid if isinstance(item, Measurement) else item for item in measurements
        ]

        await self._http.delete('/Measurements/BatchDelete', json=payload)
