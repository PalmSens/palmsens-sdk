from __future__ import annotations

import uuid

import numpy as np
import xarray as xr

from pypalmsens.lablink._reader import _assemble_dataset, _parse_array, combine_datasets

DATASET_ID = uuid.uuid4()
ROOT = {'measurement.id': 'm1', 'measurement.type': 'LSV'}


def f8(vals: list[float]) -> bytes:
    return np.asarray(vals, '<f8').tobytes()


def _dataset(type_name: str, values: list[float]) -> xr.Dataset:
    """A single-signal dataset over `point`."""
    arrays = [_parse_array(type_name, f8(values), DATASET_ID)]

    return _assemble_dataset(arrays, point_count=len(values), dataset_id=DATASET_ID)


def test_combine_single_returns_dataset() -> None:
    ds = _dataset('MeasuredCurrent', [1.0, 2.0, 3.0])
    out = combine_datasets([ds], root_attrs=ROOT, technique_id='LSV')

    assert isinstance(out, xr.Dataset)
    assert out.attrs['measurement.id'] == 'm1'
    assert dict(out.sizes) == {'point': 3}


def test_combine_matching_size_still_trees() -> None:
    a = _dataset('MeasuredCurrent', [1.0, 2.0, 3.0])
    b = _dataset('MeasuredCurrent', [4.0, 5.0, 6.0])

    out = combine_datasets([a, b], root_attrs=ROOT, technique_id='LSV')

    assert isinstance(out, xr.DataTree)
    assert sorted(out.children) == ['dataset_0', 'dataset_1']
    assert out.attrs['measurement.id'] == 'm1'

    np.testing.assert_allclose(out['dataset_0']['measured_current'], [1.0, 2.0, 3.0])
    np.testing.assert_allclose(out['dataset_1']['measured_current'], [4.0, 5.0, 6.0])


def test_combine_tree_when_signals_differ() -> None:
    a = _dataset('MeasuredCurrent', [1.0, 2.0, 3.0])
    b = _dataset('MeasuredPotential', [1.0, 2.0, 3.0])

    out = combine_datasets([a, b], root_attrs=ROOT, technique_id='LSV')

    assert isinstance(out, xr.DataTree)
    assert sorted(out.children) == ['dataset_0', 'dataset_1']
    assert out.attrs['measurement.id'] == 'm1'


def test_combine_tree_when_sizes_differ() -> None:
    a = _dataset('MeasuredCurrent', [1.0, 2.0, 3.0])
    b = _dataset('MeasuredCurrent', [1.0, 2.0, 3.0, 4.0])

    out = combine_datasets([a, b], root_attrs=ROOT, technique_id='LSV')

    assert isinstance(out, xr.DataTree)
    assert sorted(out.children) == ['dataset_0', 'dataset_1']


def test_combine_cv_children_named_scan() -> None:
    a = _dataset('MeasuredCurrent', [1.0, 2.0, 3.0])
    b = _dataset('MeasuredCurrent', [4.0, 5.0, 6.0])

    out = combine_datasets([a, b], root_attrs=ROOT, technique_id='CV')

    assert isinstance(out, xr.DataTree)
    assert sorted(out.children) == ['scan_0', 'scan_1']
