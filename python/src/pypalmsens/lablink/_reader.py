from __future__ import annotations

import asyncio
import logging
from dataclasses import dataclass
from typing import Any, Literal
from uuid import UUID

import numpy as np
import xarray as xr

from pypalmsens.lablink._client import HttpClient
from pypalmsens.lablink.models._wire import DataArrayResult, RawDataSetResult

logger = logging.getLogger(__name__)

DecodedArray = tuple[str, np.ndarray | None, dict[str, Any]]


def _timing_status() -> dict[str, object]:
    return {
        'units': '1',
        'long_name': 'timing status',
        'flag_values': [0, 1, 2],
        'flag_meanings': 'Unknown OK OverStep',
        'comment': 'integer flag, applies to all current/potential readings',
    }


def _reading_status(key: str) -> dict[str, object]:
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
    dim: str
    """Dimension to promote to."""
    source: str | None = None
    """Variable holding it."""
    sort: bool = False
    """Ascending rewrite needed."""


POINT = 'point'

Codec = Literal['float64', 'int32', 'int8', 'range', 'ticks']
"""Data type of the raw wire buffer."""


def _decode(codec: Codec, buffer: bytes) -> np.ndarray:
    """Interpret a raw buffer using its codec."""
    if codec == 'range':
        rec = np.frombuffer(buffer, dtype=[('mant', '<i4'), ('exp', '<i4')])
        return rec['mant'] * 10.0 ** rec['exp']
    if codec == 'ticks':
        # 100 ns ticks -> seconds
        return np.frombuffer(buffer, dtype='<i8') * 1e-7
    dtype = {'float64': '<f8', 'int32': '<i4', 'int8': 'i1'}[codec]
    return np.frombuffer(buffer, dtype=dtype)


@dataclass(frozen=True)
class Signal:
    var_name: str
    """Dataset variable name (single source of truth for signal names)."""
    codec: Codec
    """Wire buffer decoding strategy."""
    attrs: dict[str, object]
    """Metadata attached to the variable."""


# One entry per signal type, keyed by the `DataValueTypeVariant` wire name.
_SIGNALS: dict[str, Signal] = {
    # ranges
    'CurrentRange': Signal(
        var_name='current_range',
        codec='range',
        attrs={
            'units': 'A',
            'long_name': 'WE1 current range',
            'comment': 'range in effect for the WE1 current measurement',
        },
    ),
    'PotentialRange': Signal(
        var_name='potential_range',
        codec='range',
        attrs={
            'units': 'V',
            'long_name': 'WE1 potential range',
            'comment': 'range in effect for the WE1 potential measurement',
        },
    ),
    'WE2CurrentRange': Signal(
        var_name='we2_current_range',
        codec='range',
        attrs={
            'units': 'A',
            'long_name': 'WE2 current range',
            'comment': 'range in effect for the WE2 (bipot) current measurement',
        },
    ),
    # WE1: applied / measured
    'AppliedPotential': Signal(
        var_name='applied_potential',
        codec='float64',
        attrs={
            'units': 'V',
            'long_name': 'applied potential at WE1',
            'comment': 'WE1 vs RE',
        },
    ),
    'MeasuredPotential': Signal(
        var_name='measured_potential',
        codec='float64',
        attrs={
            'units': 'V',
            'long_name': 'measured potential at WE1',
            'ancillary_variables': 'potential_range potential_reading_flag timing_flag',
            'comment': 'WE1 vs RE',
        },
    ),
    'MeasuredWECEPotential': Signal(
        var_name='cell_potential',
        codec='float64',
        attrs={
            'units': 'V',
            'long_name': 'measured cell potential',
            'comment': 'WE1 vs CE, full cell',
        },
    ),
    'AppliedCurrent': Signal(
        var_name='applied_current',
        codec='float64',
        attrs={
            'units': 'A',
            'long_name': 'applied current at WE1',
            'comment': 'galvanostatic; not available with multiple WEs',
        },
    ),
    'MeasuredCurrent': Signal(
        var_name='measured_current',
        codec='float64',
        attrs={
            'units': 'A',
            'long_name': 'measured current at WE1',
            'ancillary_variables': 'current_range current_reading_flag timing_flag',
            'comment': 'for SWV/DPV this is the difference current',
        },
    ),
    'ForwardCurrent': Signal(
        var_name='forward_current',
        codec='float64',
        attrs={
            'units': 'A',
            'long_name': 'forward-pulse current at WE1',
            'ancillary_variables': 'forward_current_reading_flag timing_flag',
        },
    ),
    'ReverseCurrent': Signal(
        var_name='reverse_current',
        codec='float64',
        attrs={
            'units': 'A',
            'long_name': 'reverse-pulse current at WE1',
            'ancillary_variables': 'reverse_current_reading_flag timing_flag',
        },
    ),
    'AuxiliaryPotential': Signal(
        var_name='auxiliary_potential',
        codec='float64',
        attrs={
            'units': 'V',
            'long_name': 'auxiliary potential',
            'comment': 'potential at the auxiliary (second) analog input',
        },
    ),
    # WE2 (bipot)
    'AppliedWE2Potential': Signal(
        var_name='applied_w_e2_potential',
        codec='float64',
        attrs={
            'units': 'V',
            'long_name': 'applied potential at WE2',
            'comment': 'WE2 vs RE',
        },
    ),
    'MeasuredWE2Current': Signal(
        var_name='measured_w_e2_current',
        codec='float64',
        attrs={
            'units': 'A',
            'long_name': 'measured current at WE2',
            'ancillary_variables': 'we2_current_range we2_current_reading_flag timing_flag',
            'comment': 'bipot electrode',
        },
    ),
    'ForwardWE2Current': Signal(
        var_name='forward_w_e2_current',
        codec='float64',
        attrs={
            'units': 'A',
            'long_name': 'forward-pulse current at WE2',
            'ancillary_variables': 'forward_we2_current_reading_flag timing_flag',
        },
    ),
    'ReverseWE2Current': Signal(
        var_name='reverse_w_e2_current',
        codec='float64',
        attrs={
            'units': 'A',
            'long_name': 'reverse-pulse current at WE2',
            'ancillary_variables': 'reverse_we2_current_reading_flag timing_flag',
        },
    ),
    'ACWE2Current': Signal(
        var_name='ac_we2_current',
        codec='float64',
        attrs={
            'units': 'A',
            'long_name': 'AC current at WE2',
            'comment': 'EIS, bipot',
        },
    ),
    'DCWE2Current': Signal(
        var_name='dc_we2_current',
        codec='float64',
        attrs={
            'units': 'A',
            'long_name': 'DC current at WE2',
            'comment': 'EIS, bipot',
        },
    ),
    # nexus-only cell potentials
    'ACWECEPotential': Signal(
        var_name='ac_we_ce_potential',
        codec='float64',
        attrs={
            'units': 'V',
            'long_name': 'AC full-cell potential',
            'comment': 'WE1 vs CE',
        },
    ),
    'DCWECEPotential': Signal(
        var_name='dc_we_ce_potential',
        codec='float64',
        attrs={
            'units': 'V',
            'long_name': 'DC full-cell potential',
            'comment': 'WE1 vs CE',
        },
    ),
    'ACRECEPotential': Signal(
        var_name='ac_re_ce_potential',
        codec='float64',
        attrs={
            'units': 'V',
            'long_name': 'AC half-cell potential',
            'comment': 'RE vs CE',
        },
    ),
    'DCRECEPotential': Signal(
        var_name='dc_re_ce_potential',
        codec='float64',
        attrs={
            'units': 'V',
            'long_name': 'DC half-cell potential',
            'comment': 'RE vs CE',
        },
    ),
    # charge
    'Charge': Signal(
        var_name='charge',
        codec='float64',
        attrs={
            'units': 'C',
            'long_name': 'charge',
            'comment': 'charge passed during the current step or segment',
        },
    ),
    'AccumulatedCharge': Signal(
        var_name='accumulated_charge',
        codec='float64',
        attrs={
            'units': 'C',
            'long_name': 'accumulated charge',
            'comment': 'since the start of the measurement',
        },
    ),
    'ChargeCapacity': Signal(
        var_name='charge_capacity',
        codec='float64',
        attrs={
            'units': 'C',
            'long_name': 'charge capacity',
            'comment': 'of the current cycle',
        },
    ),
    'DischargeCapacity': Signal(
        var_name='discharge_capacity',
        codec='float64',
        attrs={
            'units': 'C',
            'long_name': 'discharge capacity',
            'comment': 'of the current cycle',
        },
    ),
    # AC / EIS signals
    'Frequency': Signal(
        var_name='frequency',
        codec='float64',
        attrs={
            'units': 'Hz',
            'long_name': 'frequency',
        },
    ),
    'ACPotential': Signal(
        var_name='ac_potential',
        codec='float64',
        attrs={
            'units': 'V',
            'long_name': 'AC excitation potential',
            'comment': 'applied, RMS amplitude',
        },
    ),
    'ACCurrent': Signal(
        var_name='ac_current',
        codec='float64',
        attrs={
            'units': 'A',
            'long_name': 'AC excitation current',
            'comment': 'applied, RMS amplitude',
        },
    ),
    # EIS responses
    'ImpedanceMagnitude': Signal(
        var_name='impedance_magnitude',
        codec='float64',
        attrs={
            'units': 'ohm',
            'long_name': 'impedance magnitude',
            'comment': '|Z|',
        },
    ),
    'ImpedanceReal': Signal(
        var_name='impedance_real',
        codec='float64',
        attrs={
            'units': 'ohm',
            'long_name': 'real impedance',
            'comment': "Z'",
        },
    ),
    'ImpedanceImaginary': Signal(
        var_name='impedance_imaginary',
        codec='float64',
        attrs={
            'units': 'ohm',
            'long_name': 'imaginary impedance',
            'comment': "Z'', check sign convention before plotting -Z''",
        },
    ),
    'ImpedancePhase': Signal(
        var_name='impedance_phase',
        codec='float64',
        attrs={
            'units': 'degree',
            'long_name': 'impedance phase',
            'comment': 'phase angle of Z',
        },
    ),
    'AdmittanceMagnitude': Signal(
        var_name='admittance_magnitude',
        codec='float64',
        attrs={
            'units': 'S',
            'long_name': 'admittance magnitude',
            'comment': '|Y|',
        },
    ),
    'AdmittanceReal': Signal(
        var_name='admittance_real',
        codec='float64',
        attrs={
            'units': 'S',
            'long_name': 'real admittance',
            'comment': "Y'",
        },
    ),
    'AdmittanceImaginary': Signal(
        var_name='admittance_imaginary',
        codec='float64',
        attrs={'units': 'S', 'long_name': 'imaginary admittance', 'comment': "Y''"},
    ),
    'CapacitanceReal': Signal(
        var_name='capacitance_real',
        codec='float64',
        attrs={'units': 'F', 'long_name': 'real capacitance'},
    ),
    'CapacitanceImaginary': Signal(
        var_name='capacitance_imaginary',
        codec='float64',
        attrs={'units': 'F', 'long_name': 'imaginary capacitance'},
    ),
    'CapacitanceSeries': Signal(
        var_name='capacitance_series',
        codec='float64',
        attrs={
            'units': 'F',
            'long_name': 'series capacitance',
            'comment': 'series RC model',
        },
    ),
    # derivatives / technique-specific
    'ScpValue': Signal(
        var_name='scp_value',
        codec='float64',
        attrs={
            'units': 's/V',
            'long_name': 'dt/dE',
            'comment': 'inverse derivative of potential, stripping chronopotentiometry',
        },
    ),
    'dEdt': Signal(
        var_name='dedt',
        codec='float64',
        attrs={'units': 'V/s', 'long_name': 'dE/dt'},
    ),
    # efficiencies
    'CoulombicEfficiency': Signal(
        var_name='coulombic_efficiency',
        codec='float64',
        attrs={
            'units': '%',
            'long_name': 'coulombic efficiency',
        },
    ),
    'EnergyEfficiency': Signal(
        var_name='energy_efficiency',
        codec='float64',
        attrs={
            'units': '%',
            'long_name': 'energy efficiency',
        },
    ),
    'VoltageEfficiency': Signal(
        var_name='voltage_efficiency',
        codec='float64',
        attrs={
            'units': '%',
            'long_name': 'voltage efficiency',
        },
    ),
    # custom
    'CustomUnit': Signal(
        var_name='custom_unit',
        codec='float64',
        attrs={},
    ),
    'Temperature': Signal(
        var_name='temperature',
        codec='float64',
        attrs={
            'units': 'degC',
            'long_name': 'cell temperature',
            'comment': 'measured',
        },
    ),
    # status
    'TimingStatus': Signal(
        var_name='timing_flag',
        codec='int8',
        attrs=_timing_status(),
    ),
    'CurrentReadingStatus': Signal(
        var_name='current_reading_flag',
        codec='int8',
        attrs=_reading_status('current'),
    ),
    'PotentialReadingStatus': Signal(
        var_name='potential_reading_flag',
        codec='int8',
        attrs=_reading_status('potential'),
    ),
    'ForwardCurrentReadingStatus': Signal(
        var_name='forward_current_reading_flag',
        codec='int8',
        attrs=_reading_status('forward_current'),
    ),
    'ReverseCurrentReadingStatus': Signal(
        var_name='reverse_current_reading_flag',
        codec='int8',
        attrs=_reading_status('reverse_current'),
    ),
    'WE2CurrentReadingStatus': Signal(
        var_name='we2_current_reading_flag',
        codec='int8',
        attrs=_reading_status('we2_current'),
    ),
    'ForwardWE2CurrentReadingStatus': Signal(
        var_name='forward_we2_current_reading_flag',
        codec='int8',
        attrs=_reading_status('forward_we2_current'),
    ),
    'ReverseWE2CurrentReadingStatus': Signal(
        var_name='reverse_we2_current_reading_flag',
        codec='int8',
        attrs=_reading_status('reverse_we2_current'),
    ),
    # index
    'CycleIndex': Signal(
        var_name='cycle_index',
        codec='int32',
        attrs={'units': '1', 'long_name': 'cycle'},
    ),
    'Index': Signal(
        var_name='index',
        codec='int32',
        attrs={'units': '1', 'long_name': 'sample index'},
    ),
    'LevelIndex': Signal(
        var_name='level_index',
        codec='int32',
        attrs={'units': '1', 'long_name': 'step level'},
    ),
    'ScanIndex': Signal(
        var_name='scan_index',
        codec='int32',
        attrs={'units': '1', 'long_name': 'scan'},
    ),
    'StageIndex': Signal(
        var_name='stage_index',
        codec='int32',
        attrs={'units': '1', 'long_name': 'stage'},
    ),
    # time
    'Timestamp': Signal(
        var_name='time_rel',
        codec='ticks',
        attrs={
            'units': 's',
            'long_name': 'elapsed time',
            'comment': 'relative to the start of the measurement',
        },
    ),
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
) -> DecodedArray:
    """Decode buffers into a variable name, values, and metadata.

    `array_type` is the `DataValueType` name.
    Unknown types yield `(name, None, {})`.
    """
    spec = _SIGNALS.get(array_type)
    if spec is None:
        logger.warning(
            'unknown data type %r (dataset %s, %d bytes) - hex: %s',
            array_type,
            dataset_id,
            len(buffer),
            buffer[:32].hex(),
        )
        return (array_type, None, {})

    return spec.var_name, _decode(spec.codec, buffer), spec.attrs


def _assemble_dataset(
    decoded: list[DecodedArray],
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

    async def array(self, dataset_id: UUID, raw_array: DataArrayResult) -> DecodedArray:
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
