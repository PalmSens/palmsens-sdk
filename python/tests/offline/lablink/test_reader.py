from __future__ import annotations

import uuid
from collections.abc import Callable
from types import SimpleNamespace

import numpy as np
import pytest
import xarray as xr
from typing_extensions import override

from pypalmsens.lablink._reader import (
    _SIGNALS,
    DecodedArray,
    RawDatasetReader,
    _assemble_dataset,
    _parse_array,
    promote,
    same_signals,
)
from pypalmsens.lablink.models._wire import DataValueTypeVariant

DATASET_ID = uuid.uuid4()


def f8(vals: list[float]) -> bytes:
    return np.asarray(vals, '<f8').tobytes()


def i4(vals: list[int]) -> bytes:
    return np.asarray(vals, '<i4').tobytes()


def i1(vals: list[int]) -> bytes:
    return np.asarray(vals, 'i1').tobytes()


def ticks(seconds: list[float]) -> bytes:
    """Timestamps are 100 ns ticks (i64)."""
    return np.asarray([int(s * 1e7) for s in seconds], '<i8').tobytes()


def decoded(*specs: tuple[str, bytes]) -> list[DecodedArray]:
    return [_parse_array(type_name, buf, DATASET_ID) for type_name, buf in specs]


@pytest.mark.parametrize(
    ('array_type', 'func', 'exp_name', 'exp_values'),
    [
        ('MeasuredCurrent', f8, 'measured_current', [1e-3, 2e-3, -3e-3]),
        ('AppliedPotential', f8, 'applied_potential', [0.1, 0.2]),
        ('ImpedanceMagnitude', f8, 'impedance_magnitude', [10.0, 20.0]),
        ('dEdt', f8, 'dedt', [1.0, 2.0]),
        ('ACCurrent', f8, 'ac_current', [1.0, 2.0]),
        ('TimingStatus', i1, 'timing_flag', [0, 1, 2]),
        ('CurrentReadingStatus', i1, 'current_reading_flag', [0, 4]),
        ('CycleIndex', i4, 'cycle_index', [0, 1, 1, 2]),
        ('Index', i4, 'index', [0, 1, 2]),
        ('Timestamp', ticks, 'time_rel', [0.0, 0.5, 1.0]),
    ],
)
def test_parse_array(
    array_type: str,
    func: Callable[[list[float]], bytes],
    exp_name: str,
    exp_values: list[float],
) -> None:
    buffer = func(exp_values)
    name, data, attrs = _parse_array(array_type, buffer, DATASET_ID)

    assert exp_name == name
    assert data is not None
    assert isinstance(attrs, dict)

    np.testing.assert_allclose(data, exp_values)


@pytest.mark.parametrize(
    ('array_type', 'buffer', 'exp_name', 'exp_values'),
    [
        ('CurrentRange', i4([500, -3, 1, -2]), 'current_range', [0.5, 0.01]),
        ('WE2CurrentRange', i4([1, -3]), 'we2_current_range', [1e-3]),
    ],
)
def test_parse_array_ranges(
    array_type: str,
    buffer: bytes,
    exp_name: str,
    exp_values: list[float],
) -> None:
    name, data, attrs = _parse_array(array_type, buffer, DATASET_ID)

    assert name == exp_name
    assert data is not None
    assert isinstance(attrs, dict)

    np.testing.assert_allclose(data, exp_values)


def test_parse_array_attrs() -> None:
    _, _, attrs = _parse_array('MeasuredPotential', f8([0.1]), DATASET_ID)

    assert attrs['units'] == 'V'
    assert 'ancillary_variables' in attrs


def test_assemble_simple() -> None:
    datasets = decoded(
        ('MeasuredCurrent', f8([1.0, 2.0, 3.0])),
        ('TimingStatus', i1([1, 1, 1])),
    )
    ds = _assemble_dataset(
        datasets,
        point_count=3,
        dataset_id=DATASET_ID,
    )

    assert dict(ds.sizes) == {'point': 3}
    assert set(ds.data_vars) == {'measured_current', 'timing_flag'}
    assert list(ds.coords['point'].values) == [0, 1, 2]

    assert ds.attrs['dataset.id'] == str(DATASET_ID)
    assert ds.attrs['dataset.n_points'] == 3


def test_assemble_dedup_keeps_first(caplog: pytest.LogCaptureFixture) -> None:
    datasets = decoded(
        ('MeasuredCurrent', f8([1.0, 2.0])),
        ('MeasuredCurrent', f8([9.0, 9.0])),  # drop duplicate
    )
    ds = _assemble_dataset(
        datasets,
        point_count=2,
        dataset_id=DATASET_ID,
    )

    assert set(ds.data_vars) == {'measured_current'}
    assert 'duplicate signal name' in caplog.text

    np.testing.assert_allclose(ds['measured_current'].values, [1.0, 2.0])


def test_assemble_ancillary_vars_resolve() -> None:
    datasets = decoded(
        ('MeasuredPotential', f8([0.1, 0.2, 0.3])),
        ('PotentialRange', i4([1, -3, 1, -3, 1, -3])),
        ('PotentialReadingStatus', i1([0, 0, 0])),
        ('MeasuredCurrent', f8([0.0, 0.0, 0.0])),
        ('CurrentRange', i4([1, -3, 1, -3, 1, -3])),
        ('CurrentReadingStatus', i1([0, 0, 0])),
        ('TimingStatus', i1([1, 1, 1])),
    )

    ds = _assemble_dataset(
        datasets,
        point_count=3,
        dataset_id=DATASET_ID,
    )

    for var in ds.data_vars:
        for token in ds[var].attrs.get('ancillary_variables', '').split():
            assert token in ds.data_vars, f'dangling ancillary {token!r} on {var!r}'


def _signal_ds(type_name: str, values: list[float]) -> xr.Dataset:
    arrays = decoded((type_name, f8(values)))

    return _assemble_dataset(arrays, point_count=len(values), dataset_id=DATASET_ID)


def test_same_signals_true() -> None:
    a = _signal_ds('MeasuredCurrent', [1.0, 2.0])
    b = _signal_ds('MeasuredCurrent', [3.0, 4.0])

    assert same_signals([a, b])


def test_same_signals_false_different_vars() -> None:
    a = _signal_ds('MeasuredCurrent', [1.0, 2.0])
    b = _signal_ds('MeasuredPotential', [1.0, 2.0])

    assert not same_signals([a, b])


def test_same_signals_false_different_sizes() -> None:
    a = _signal_ds('MeasuredCurrent', [1.0, 2.0])
    b = _signal_ds('MeasuredCurrent', [1.0, 2.0, 3.0])

    assert not same_signals([a, b])


def _create_dataset(name: str, values: list[float]) -> xr.Dataset:
    data_vars = {
        name: ('point', np.asarray(values, float)),
    }
    coords = {'point': np.arange(len(values))}

    return xr.Dataset(data_vars, coords=coords)


def test_promote_monotonic_swaps_dim() -> None:
    ds = _create_dataset('applied_potential', [0.1, 0.2, 0.3])

    out = promote(ds, 'LSV')

    assert tuple(out.sizes) == ('applied_potential',)
    assert 'applied_potential' in out.coords


def test_promote_coordinate_only_technique_stays_point() -> None:
    ds = _create_dataset('applied_potential', [0.1, 0.2, 0.1])

    out = promote(ds, 'CV')

    assert tuple(out.sizes) == ('point',)


def test_promote_eis_sorts_ascending() -> None:
    ds = _create_dataset('frequency', [50.0, 20.0, 10.0])

    out = promote(ds, 'EIS')

    assert tuple(out.sizes) == ('frequency',)
    np.testing.assert_allclose(out['frequency'].values, [10.0, 20.0, 50.0])


class _FakeReader(RawDatasetReader):
    """Reader whose fetch returns canned bytes keyed by values id."""

    def __init__(self, buffers: dict[uuid.UUID, bytes]) -> None:
        super().__init__(http=None)  # type: ignore[arg-type]
        self._buffers: dict[uuid.UUID, bytes] = buffers

    @override
    async def _fetch(self, dataset_id: uuid.UUID, values_id: uuid.UUID) -> bytes:
        return self._buffers[values_id]


def _raw_array(type_name: str, values_id: uuid.UUID) -> SimpleNamespace:
    return SimpleNamespace(
        DataValueType=SimpleNamespace(name=type_name), DataValuesId=values_id
    )


def _raw_dataset(point_count: int, arrays: list[SimpleNamespace]) -> SimpleNamespace:
    return SimpleNamespace(DataSetId=DATASET_ID, PointCount=point_count, DataArrays=arrays)


@pytest.mark.asyncio
async def test_dataset_fetches_all_arrays(caplog: pytest.LogCaptureFixture) -> None:
    v1, v2, v3 = uuid.uuid4(), uuid.uuid4(), uuid.uuid4()
    reader = _FakeReader({v1: f8([1.0, 2.0, 3.0]), v2: i1([1, 1, 1]), v3: b'\x00'})
    arrays = [
        _raw_array('MeasuredCurrent', v1),
        _raw_array('TimingStatus', v2),
        _raw_array('IDoNotExist', v3),
    ]
    raw = _raw_dataset(3, arrays)

    ds = await reader.dataset(raw)  # type: ignore[arg-type]

    assert set(ds.data_vars) == {'measured_current', 'timing_flag'}  # IDoNotExist dropped
    assert dict(ds.sizes) == {'point': 3}
    assert 'unable to decode' in caplog.text


def test_signals_match_datavaluetypevariant() -> None:
    """_SIGNALS must exactly match the DataValueTypeVariant wire spec."""
    wire_names = {member.name for member in DataValueTypeVariant}
    signal_keys = set(_SIGNALS)

    missing = wire_names - signal_keys
    extra = signal_keys - wire_names

    assert not missing, f'data types missing from _SIGNALS: {sorted(missing)}'
    assert not extra, f'_SIGNALS entries not in DataValueTypeVariant: {sorted(extra)}'
