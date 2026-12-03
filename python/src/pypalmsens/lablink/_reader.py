from __future__ import annotations

import asyncio
import logging
from dataclasses import dataclass
from typing import Any
from uuid import UUID

import numpy as np
import xarray as xr

from pypalmsens.lablink._client import HttpClient
from pypalmsens.lablink.models._wire import DataArrayResult, RawDataSetResult

from ._data import _camel_to_snake

logger = logging.getLogger(__name__)


def _decode_range(pairs: np.ndarray) -> np.ndarray:
    """(mantissa, exponent) int32 pairs -> physical value: (500, -3) -> 0.5."""
    return pairs[:, 0].astype(np.float64) * np.power(10.0, pairs[:, 1].astype(np.int64))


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


@dataclass(frozen=True)
class Axis:
    # dimension to promote to
    dim: str
    # variable holding it
    source: str | None = None
    # ascending rewrite needed
    sort: bool = False


POINT = 'point'

FLOAT64_SIGNALS = {
    # WE1: applied / measured
    'AppliedPotential',
    'MeasuredPotential',
    'MeasuredWECEPotential',
    'AppliedCurrent',
    'MeasuredCurrent',
    'ForwardCurrent',
    'ReverseCurrent',
    'AuxiliaryPotential',
    # WE2 (bipot)
    'AppliedWE2Potential',
    'MeasuredWE2Current',
    'ForwardWE2Current',
    'ReverseWE2Current',
    'ACWE2Current',
    'DCWE2Current',
    # nexus-only cell potentials
    'ACWECEPotential',
    'DCWECEPotential',
    'ACRECEPotential',
    'DCRECEPotential',
    # charge
    'Charge',
    'AccumulatedCharge',
    'ChargeCapacity',
    'DischargeCapacity',
    # AC / EIS signals
    'Frequency',
    'ACPotential',
    'ACCurrent',
    # EIS responses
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
    # derivatives / technique-specific
    'ScpValue',
    'dEdt',
    # efficiencies
    'CoulombicEfficiency',
    'EnergyEfficiency',
    'VoltageEfficiency',
    # custom
    'Temperature',
}
STATUS_SIGNALS = {
    'TimingStatus',
    'CurrentReadingStatus',
    'PotentialReadingStatus',
    'ForwardCurrentReadingStatus',
    'ReverseCurrentReadingStatus',
    'WE2CurrentReadingStatus',
    'ForwardWE2CurrentReadingStatus',
    'ReverseWE2CurrentReadingStatus',
}
INDEX_SIGNALS = {
    'CycleIndex',
    'Index',
    'LevelIndex',
    'ScanIndex',
    'StageIndex',
}

RANGE_SIGNALS = {
    'CurrentRange',
    'PotentialRange',
    'WE2CurrentRange',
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
    'CapacitanceReal': {
        'units': 'F',
        'long_name': 'real capacitance',
    },
    'CapacitanceImaginary': {
        'units': 'F',
        'long_name': 'imaginary capacitance',
    },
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
    'CycleIndex': {
        'units': '1',
        'long_name': 'cycle',
    },
    'Index': {
        'units': '1',
        'long_name': 'sample index',
    },
    'LevelIndex': {
        'units': '1',
        'long_name': 'step level',
    },
    'ScanIndex': {
        'units': '1',
        'long_name': 'scan',
    },
    'StageIndex': {
        'units': '1',
        'long_name': 'stage',
    },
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
    'WE2CurrentRange': 'we2_current_range',
    'ACWECEPotential': 'ac_we_ce_potential',
    'DCWECEPotential': 'dc_we_ce_potential',
    'ACRECEPotential': 'ac_re_ce_potential',
    'DCRECEPotential': 'dc_re_ce_potential',
    'MeasuredWECEPotential': 'cell_potential',
}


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
    'MA': Axis('time_rel', 'time_rel'),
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


def _is_monotonic(v: np.ndarray) -> bool:
    if len(v) < 2:
        return False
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


def same_signals(datasets: list[xr.Dataset]) -> bool:
    """True when every dataset carries the same variables and dimension sizes."""
    keys = [{k for k in ds.data_vars} for ds in datasets]
    dims = {tuple(ds.sizes.items()) for ds in datasets}
    return len(dims) == 1 and all(k == keys[0] for k in keys) and bool(keys[0])


def combine_datasets(
    datasets: list[xr.Dataset], *, root_attrs: dict[str, Any], technique_id: str
) -> xr.Dataset | xr.DataTree:
    """Promote axes, then merge datasets into one Dataset or a DataTree.

    - a single dataset is returned directly
    - multiple datasets with matching variables/sizes are concatenated
      along a new `scan` dimension
    - everything else becomes a [xarray.DataTree][] of sub-datasets.

    Measurement attributes are attached to the result.
    """
    datasets = [promote(ds, technique_id) for ds in datasets]

    if not datasets:
        return xr.Dataset(attrs=dict(root_attrs))

    if len(datasets) == 1:
        ds = datasets[0]
        ds.attrs.update(root_attrs)
        return ds

    if same_signals(datasets):
        ds = xr.concat(
            datasets,
            dim='scan',
            join='outer',
            coords='minimal',
            compat='override',
            combine_attrs='override',
        )
        ds = ds.assign_coords(scan=np.arange(len(datasets)))
        ds.attrs.update(root_attrs)
        return ds

    tree = xr.DataTree.from_dict({f'dataset_{i}': ds for i, ds in enumerate(datasets)})
    tree.attrs.update(root_attrs)
    return tree


def _parse_array(
    array_type: str,
    buffer: bytes,
    dataset_id: UUID,
) -> tuple[str, np.ndarray | None, dict[str, Any]]:
    """Decode buffers into a variable name, values, and metadata.

    `array_type` is the `DataValueType` name.
    Unknown types yield `(name, None, {})`.
    """
    attrs = SIGNAL_METADATA.get(array_type, {})
    name = ARRAY_NAMES.get(array_type, _camel_to_snake(array_type))

    if array_type in RANGE_SIGNALS:
        pairs = np.frombuffer(buffer, dtype='<i4').reshape(-1, 2)
        data = _decode_range(pairs)

    elif array_type in FLOAT64_SIGNALS:
        # explicit LE, not native '=f8'
        data = np.frombuffer(buffer, dtype='<f8')

    elif array_type in STATUS_SIGNALS:
        data = np.frombuffer(buffer, dtype='i1')

    elif array_type in INDEX_SIGNALS:
        data = np.frombuffer(buffer, dtype='<i4')

    elif array_type == 'Timestamp':
        data = np.frombuffer(buffer, dtype='<i8') * 1e-7

    else:
        logger.warning(
            'unknown data type %r (dataset %s, %d bytes) - hex: %s',
            array_type,
            dataset_id,
            len(buffer),
            buffer[:32].hex(),
        )
        return (name, None, {})

    return name, data, attrs


def _assemble_dataset(
    decoded: list[tuple[str, np.ndarray | None, dict[str, Any]]],
    *,
    point_count: int,
    dataset_id: UUID,
) -> xr.Dataset:
    """Assemble decoded arrays into a Dataset."""
    data_vars: dict[str, tuple[str, np.ndarray, dict[str, Any]]] = {}
    lengths: dict[str, int] = {}

    for name, data, attrs in decoded:
        if data is None:
            logger.warning('%s: unable to decode signal name %r', dataset_id, name)
            continue

        if name in data_vars:
            logger.warning(
                '%s: duplicate signal name %r: keeping the first one', dataset_id, name
            )
            continue

        data_vars[name] = (POINT, data, attrs)
        lengths[name] = int(data.size)

    if not all(n == point_count for n in lengths.values()):
        logger.warning('array lengths do not match expected number of points: %d', point_count)

    return xr.Dataset(
        data_vars=data_vars,
        coords={POINT: np.arange(point_count)},
        attrs={'dataset.id': str(dataset_id), 'dataset.n_points': point_count},
    )


class RawDatasetReader:
    """Fetches raw Lablink arrays and decodes them into xarray objects."""

    def __init__(self, http: HttpClient) -> None:
        self._http = http

    async def _fetch(self, dataset_id: UUID, values_id: UUID) -> bytes:
        response = await self._http.get(f'DataSets/{dataset_id}/{values_id}')
        return response.content

    async def array(
        self, dataset_id: UUID, raw_array: DataArrayResult
    ) -> tuple[str, np.ndarray | None, dict[str, Any]]:
        buffer = await self._fetch(dataset_id, raw_array.DataValuesId)
        return _parse_array(raw_array.DataValueType.name, buffer, dataset_id)

    async def dataset(self, raw_dataset: RawDataSetResult) -> xr.Dataset:
        dataset_id = raw_dataset.DataSetId
        decoded = await asyncio.gather(
            *(self.array(dataset_id, array) for array in raw_dataset.DataArrays)
        )
        return _assemble_dataset(
            decoded, point_count=raw_dataset.PointCount, dataset_id=dataset_id
        )
