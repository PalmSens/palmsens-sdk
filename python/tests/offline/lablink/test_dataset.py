from types import SimpleNamespace

import pytest

from pypalmsens.lablink.models._mapping import _build_params

FLAT = {
    'Potential': '[0]',
    'IntervalTime': '[0.01]',
    'RunTime': '[0.1]',
    'PotentialOCP': '[false]',
    'CellModeAfterMeasurement': '["CellModeAfterMeasurementOff"]',
}

LEVELS = {
    'Levels': '2',
    'Levels/0/Level/AppliedCurrent': '[0.5]',
    'Levels/0/Level/RunTime': '[0.1]',
    'Levels/0/Level/UseMinimumPotentialLimit': '[false]',
    'Levels/0/Level/UseMaximumPotentialLimit': '[false]',
    'Levels/0/Level/RecordLevel': '[true]',
    'Levels/1/Level/AppliedCurrent': '[0.3]',
    'Levels/1/Level/RunTime': '[0.2]',
    'Levels/1/Level/UseMinimumPotentialLimit': '[false]',
    'Levels/1/Level/UseMaximumPotentialLimit': '[false]',
    'Levels/1/Level/RecordLevel': '[true]',
}


def mock(params: dict[str, str]) -> SimpleNamespace:
    return SimpleNamespace(Parameters=params)


def test_flat_params(data_regression):
    attrs = _build_params(mock(FLAT))
    data_regression.check(attrs)


def test_levels(data_regression):
    attrs = _build_params(mock(LEVELS))
    data_regression.check(attrs)


@pytest.mark.parametrize('source', [FLAT, LEVELS], ids=['flat', 'levels'])
def test_attrs(source):
    inp = mock(source)
    attrs = _build_params(inp)
    for key, value in attrs.items():
        assert isinstance(value, (str, int, float, bool)), key


# @pytest.mark.parametrize('method_file', DATA)
# def test_regression(method_file: Path, data_regression: DataRegressionFixture) -> None:
#     """Use `pytest --force-regen` to regenerate regression data."""
#     with open(method_file) as f:
#         dct = yaml.safe_load(f)

#     method = technique_adapter.validate_python(dct)

#     try:
#         payload = to_payload(method)
#     except NotImplementedError as exc:
#         pytest.skip(f'{method_file.stem} is guarded: {exc}')

#     data_regression.check(payload)
