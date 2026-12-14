from __future__ import annotations

import datetime
import json
import re
from typing import Any

from pypalmsens.lablink.models._wire import (
    FirmwareVersionResult,
    HardwareVersionResult,
    MethodResult,
)

from .._techniques import WIRE_TO_SPEC
from . import _wire
from ._public import (
    InstrumentInfo,
    LablinkInfo,
    MeasurementInfo,
    MeasurementInstrumentInfo,
    MeasurementMethodInfo,
    MeasurementSoftwareInfo,
)

MANUFACTURER = 'PalmSens'


class TranslationError(Exception):
    """Raised when the hub returned data that cannot be mapped."""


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

    if isinstance(value, bool):
        value = int(value)
    elif isinstance(value, (int, float)):
        for suffix, unit in PARAM_UNITS:
            if name.endswith(suffix):
                new_name = f'{new_name}_{unit}'
                break

    return new_name, value


def _build_params(wire: MethodResult) -> dict[str, Any]:
    attrs = {}

    for name, raw in wire.Parameters.items():
        if name.startswith('Curves'):
            continue
        if name.startswith('Levels/'):
            _, index, _, name = name.split('/')
            prefix = f'level.{index}.'
        else:
            prefix = ''

        new_name, value = _convert_raw(name, raw)
        if value is not None:
            param = f'{prefix}{new_name}'
            attrs[param] = value

    return attrs


def _to_lablink_info(data: _wire.LablinkInfoResult) -> LablinkInfo:
    """Translate a `LablinkInfoResult` wire model to the public `LablinkInfo`."""
    if data is None:
        raise TranslationError('no info payload returned')

    if data.Name is None:
        raise TranslationError("payload is missing 'Name'")

    if data.Version is None:
        raise TranslationError("payload is missing 'Version'")

    return LablinkInfo(
        name=data.Name,
        version=data.Version,
        special_version=data.SpecialVersion or '',
        os_version=data.OsVersion or '',
        model=data.LablinkModel or '',
        serial_number=(data.Serial.Serial if data.Serial and data.Serial.Serial else ''),
        is_measuring=data.IsMeasuring or False,
    )


def _to_instrument_info(data: dict[str, Any]) -> InstrumentInfo:
    """Map a raw instrument dict to an InstrumentInfo."""
    return InstrumentInfo(
        custom_name=data['CustomInstrumentName'] or None,
        default_name=data['DefaultInstrumentName'],
        is_claimed=data['IsClaimed'],
        claim_owner=data['ClaimOwnerUsername'] or None,
        is_in_error=data['IsInErrorState'],
        is_measuring=data['IsMeasuring'],
        model=data['Model'],
        multichannel_id=data['MultiChannelId'],
        multichannel_index=data['MultiChannelIndex'],
        in_multichannel_group=data['BelongsToMultiChannelInstrument'],
    )


def _to_measurement_info(dto: _wire.MeasurementResult) -> MeasurementInfo:
    from pypalmsens import __version__ as ps_version

    epoch = datetime.datetime(1970, 1, 1, tzinfo=datetime.UTC)
    created = dto.CreatedOn or dto.LastModifiedOn or epoch
    modified = dto.LastModifiedOn or created

    assert dto.Id

    instrument = MeasurementInstrumentInfo(
        manufacturer=MANUFACTURER,
        serial_number=dto.Instrument.Serial.Serial,
        model=dto.Instrument.Model.name,
        firmware_version=_version(dto.Instrument.FirmwareVersion),
        firmware_release_date=dto.Instrument.FirmwareVersion.ReleaseDate,
        hardware_version=_version(dto.Instrument.HardwareVersion),
        multichannel_index=dto.Instrument.MultiChannelIndex,
        multichannel_group=dto.Instrument.MutliChannelGroupName or '',
        multichannel_id=dto.Instrument.MultiChannelId or '',
    )

    software = MeasurementSoftwareInfo(
        name='PyPalmSens',
        version=ps_version,
    )

    method = MeasurementMethodInfo(
        guid=str(dto.Method.Id),
        name=dto.Method.Technique.name,
        created=dto.Method.CreatedOn,
        modified=dto.Method.LastModifiedOn,
    )

    parameters = _build_params(dto.Method)

    return MeasurementInfo(
        guid=str(dto.Id),
        name=dto.Name,
        operator=dto.UserName,
        created=created,
        modified=modified,
        type=WIRE_TO_SPEC[dto.Method.Technique].acronym,
        instrument=instrument,
        software=software,
        method=method,
        parameters=parameters,
    )
