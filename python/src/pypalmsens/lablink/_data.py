"""Submodule for measurement data arrays and datasets."""

from __future__ import annotations

import json
import re
from datetime import datetime, timezone
from typing import Any

from ._techniques import WIRE_TO_SPEC
from .models._wire import (
    FirmwareVersionResult,
    HardwareVersionResult,
    MeasurementResult,
    MethodResult,
)

SCHEMA_VERSION = 1
MANUFACTURER = 'PalmSens'


def _to_isodate(v: datetime):
    """datetime -> '...Z', datetime.min -> None"""
    if v is None or getattr(v, 'year', 1) <= 1:
        return None
    if v.tzinfo is None:
        v = v.replace(tzinfo=timezone.utc)
    return v.astimezone(timezone.utc).isoformat(timespec='milliseconds').replace('+00:00', 'Z')


def _version(cls: HardwareVersionResult | FirmwareVersionResult) -> str:
    if isinstance(cls, HardwareVersionResult):
        parts = cls.Major, cls.Minor, 0
    else:
        parts = cls.Major, cls.Minor, cls.Patch

    return '.'.join(str(part) for part in parts)


PARAM_RENAMES = {
    'PotentialOCP': 'potential_ocp',
    'MeasureWEPotential': 'measure_we_potential',
    'BeginPotentialOCP': 'begin_potential_ocp',
    'EndPotentialOCP': 'end_potential_ocp',
    'EquilibrationPotentialOCP': 'equilibration_potential_ocp',
    'MeasureDCCurrent': 'measure_dc_current',
    'MeasureWECurrent': 'measure_we_current',
    'PADMode': 'pad_mode',
    'PotentialDirectCurrentOCP': 'potential_direct_current_ocp',
    'Vertex1PotentialOCP': 'vertex1_potential_ocp',
    'Levels': 'level_count',
}


PARAM_UNITS = (
    ('Amplitude', 'V'),
    ('Charge', 'c'),
    ('Current', 'a'),
    ('CurrentRange', 'a'),
    ('Frequency', 'hz'),
    ('Potential', 'v'),
    ('PotentialRange', 'v'),
    ('ScanRate', 'v_per_s'),
    ('Time', 's'),
)


CAMEL_PATTERN = re.compile(
    r"""
    (?<=[a-z0-9])      # previous char is lowercase letter or digit
    (?=[A-Z])          # next char is uppercase letter
    |
    (?<=[A-Z])         # previous char is uppercase
    (?=[A-Z][a-z])     # followed by uppercase then lowercase (acronym end)
    """,
    re.VERBOSE,
)


def _camel_to_snake(name: str) -> str:
    return CAMEL_PATTERN.sub('_', name).lower()


def _convert_raw(name: str, raw: Any):
    try:
        new_name = PARAM_RENAMES[name]
    except KeyError:
        new_name = _camel_to_snake(name)

    seq = json.loads(raw)
    if isinstance(seq, list):
        value = seq[0]
    else:
        value = seq

    if not isinstance(value, bool) and isinstance(value, (int, float)):
        for suffix, unit in PARAM_UNITS:
            if name.endswith(suffix):
                new_name = f'{new_name}_{unit}'
                break

    return new_name, value


def _build_params(wire: MethodResult) -> dict[str, Any]:
    attrs = {}
    for name, raw in wire.Parameters.items():
        if name.startswith('Levels/'):
            _, index, _, name = name.split('/')
            prefix = f'params.level.{index}'
        else:
            prefix = 'params'

        new_name, value = _convert_raw(name, raw)
        if value is not None:
            param = f'{prefix}.{new_name}'
            attrs[param] = value

    return attrs


def build_attrs(wire: MeasurementResult, *, data_origin: str = 'raw') -> dict[str, Any]:
    """Flatten a PalmSens wire record into Dataset.attrs-ready metadata."""
    from pypalmsens import __version__ as ps_version

    attrs: dict[str, Any] = {
        'schema_version': SCHEMA_VERSION,
        'measurement.data_origin': data_origin,
        'measurement.id': str(wire.Id),
        'measurement.name': wire.Name,
        'measurement.operator': wire.UserName,
        'measurement.created': _to_isodate(wire.CreatedOn) or '',
        'measurement.modified': _to_isodate(wire.LastModifiedOn) or '',
        'measurement.type': WIRE_TO_SPEC[wire.Method.Technique].acronym,
        'software.name': 'PyPalmSens',
        'software.version': ps_version,
        'method.id': str(wire.Method.Id),
        'method.name': wire.Method.Technique.name,
        # 'method.created_by': wire.Method.UserName,  #  ?
        'method.created': _to_isodate(wire.Method.CreatedOn),
        'method.modified': _to_isodate(wire.Method.LastModifiedOn),
        'instrument.manufacturer': MANUFACTURER,
        'instrument.serial_number': wire.Instrument.Serial.Serial,
        'instrument.model': wire.Instrument.Model.name,
        'instrument.firmware_version': _version(wire.Instrument.FirmwareVersion),
        'instrument.firmware_release_date': _to_isodate(
            wire.Instrument.FirmwareVersion.ReleaseDate
        )
        or '',
        'instrument.hardware_version': _version(wire.Instrument.HardwareVersion),
        'instrument.multichannel_index': wire.Instrument.MultiChannelIndex,
        'instrument.multichannel_group': wire.Instrument.MutliChannelGroupName or '',
        'instrument.multichannel_id': wire.Instrument.MultiChannelId or '',
    }

    param_attrs = _build_params(wire.Method)
    attrs.update(param_attrs)

    return attrs
