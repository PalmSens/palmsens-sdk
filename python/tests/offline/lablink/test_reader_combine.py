"""Offline tests for ``combine_datasets``: the single / concat / tree branches."""

from __future__ import annotations

import uuid

import numpy as np
import pytest

pytest.importorskip('xarray')

import xarray as xr

from pypalmsens.lablink._reader import _assemble_dataset, _parse_array, combine_datasets

DATASET_ID = uuid.uuid4()
ROOT = {'measurement.id': 'm1', 'measurement.type': 'LSV'}


def f8(vals: list[float]) -> bytes:
    return np.asarray(vals, '<f8').tobytes()


def _ds(type_name: str, values: list[float]) -> xr.Dataset:
    """A single-signal dataset over `point`; LSV promotion is a no-op for these."""
    arrays = [_parse_array(type_name, f8(values), DATASET_ID)]
    return _assemble_dataset(arrays, point_count=len(values), dataset_id=DATASET_ID)


def test_combine_single_returns_dataset() -> None:
    ds = _ds('MeasuredCurrent', [1.0, 2.0, 3.0])
    out = combine_datasets([ds], root_attrs=ROOT, technique_id='LSV')
    assert isinstance(out, xr.Dataset)
    assert out.attrs['measurement.id'] == 'm1'
    assert dict(out.sizes) == {'point': 3}


def test_combine_concat_matching() -> None:
    a = _ds('MeasuredCurrent', [1.0, 2.0, 3.0])
    b = _ds('MeasuredCurrent', [4.0, 5.0, 6.0])
    out = combine_datasets([a, b], root_attrs=ROOT, technique_id='LSV')
    assert isinstance(out, xr.Dataset)
    assert dict(out.sizes) == {'scan': 2, 'point': 3}
    np.testing.assert_array_equal(out.coords['scan'].values, [0, 1])
    np.testing.assert_allclose(
        out['measured_current'].values, [[1.0, 2.0, 3.0], [4.0, 5.0, 6.0]]
    )
    assert out.attrs['measurement.id'] == 'm1'


def test_combine_tree_when_signals_differ() -> None:
    a = _ds('MeasuredCurrent', [1.0, 2.0, 3.0])
    b = _ds('MeasuredPotential', [1.0, 2.0, 3.0])
    out = combine_datasets([a, b], root_attrs=ROOT, technique_id='LSV')
    assert isinstance(out, xr.DataTree)
    assert sorted(out.children) == ['dataset_0', 'dataset_1']
    assert out.attrs['measurement.id'] == 'm1'


def test_combine_tree_when_sizes_differ() -> None:
    # same variables, different sizes -> not concatenable, so a tree
    a = _ds('MeasuredCurrent', [1.0, 2.0, 3.0])
    b = _ds('MeasuredCurrent', [1.0, 2.0, 3.0, 4.0])
    out = combine_datasets([a, b], root_attrs=ROOT, technique_id='LSV')
    assert isinstance(out, xr.DataTree)
