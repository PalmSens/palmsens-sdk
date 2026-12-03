from __future__ import annotations

import json
from typing import TYPE_CHECKING

from .._techniques import TECHNIQUE_BY_ID
from ._builders import ParamDict, _GroupValue, _RawWireValue

if TYPE_CHECKING:
    from ..._types import MethodTypeCompatible


def _to_parameters(method: MethodTypeCompatible) -> ParamDict:
    """Build the decoded parameter dict for a technique."""
    spec = TECHNIQUE_BY_ID.get(method.id)
    if spec is None or spec.builder is None:
        raise NotImplementedError(f'Lablink does not support technique id {method.id!r}')

    params = spec.builder(method)
    params['Name'] = spec.wire.value
    return params


def _serialize(value: float | bool | str) -> str:
    """Serialize one parameter value, matching C# `MethodParametersExtensions`."""
    if isinstance(value, _GroupValue):
        # Group counts are written bare, without the [...] wrapper.
        return str(value)
    if isinstance(value, _RawWireValue):
        ret = str(value)
    elif isinstance(value, bool):
        ret = 'true' if value else 'false'
    elif isinstance(value, str):
        ret = json.dumps(value)
    elif isinstance(value, int):
        ret = str(value)
    else:
        mantissa, _, exponent = format(float(value), '.7g').partition('e')
        if exponent:
            ret = f'{mantissa}E{int(exponent):+03d}'
        else:
            ret = mantissa

    return f'[{ret}]'


def to_payload(method: MethodTypeCompatible) -> dict[str, object]:
    """Build the `StartMeasurementCommand` payload for a technique.

    Values are formatted exactly like the C# mapper writes them.
    This matches the `dict[str, str]` the hub expects (`MethodParameters`).

    Notes:

    - Numbers are not JSON-encoded: C# formats doubles with `G7`, which prints
        `1` rather than `1.0`, and falls back to `E` notation for magnitudes
        below `1e-4` (for example `[1E-05]`).

    - Ranges are fixed-point decimals in base units that keep their scale, so
        `100nA` is `[0.000000100]`. See [_wire_range][]

    """
    params = _to_parameters(method)
    return {
        'Technique': TECHNIQUE_BY_ID[method.id].wire.value,
        'MethodParameters': {key: _serialize(value) for key, value in params.items()},
    }
