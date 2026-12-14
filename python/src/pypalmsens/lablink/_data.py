"""Submodule for measurement data arrays and datasets."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from pypalmsens.lablink.models._public import MeasurementInfo

SCHEMA_VERSION = 1


def _to_isodate(v: datetime):
    """datetime -> '...Z', datetime.min -> None"""
    if v is None or getattr(v, 'year', 1) <= 1:
        return None
    if v.tzinfo is None:
        v = v.replace(tzinfo=timezone.utc)
    return v.astimezone(timezone.utc).isoformat(timespec='milliseconds').replace('+00:00', 'Z')


def build_attrs(measurement: MeasurementInfo, *, data_origin: str = 'raw') -> dict[str, Any]:
    """Flatten a MeasurementInfo object into Dataset.attrs-ready metadata."""
    attrs: dict[str, Any] = {
        'schema_version': SCHEMA_VERSION,
        'measurement.data_origin': data_origin,
        'measurement.id': measurement.guid,
        'measurement.name': measurement.name,
        'measurement.operator': measurement.operator,
        'measurement.created': _to_isodate(measurement.created) or '',
        'measurement.modified': _to_isodate(measurement.modified) or '',
        'measurement.type': measurement.type,
        'software.name': measurement.software.name,
        'software.version': measurement.software.version,
        'method.id': measurement.method.guid,
        'method.name': measurement.method.name,
        'method.created': _to_isodate(measurement.created),
        'method.modified': _to_isodate(measurement.modified),
        'instrument.manufacturer': measurement.instrument.manufacturer,
        'instrument.serial_number': measurement.instrument.serial_number,
        'instrument.model': measurement.instrument.model,
        'instrument.firmware_version': measurement.instrument.firmware_version,
        'instrument.firmware_release_date': _to_isodate(
            measurement.instrument.firmware_release_date
        )
        if measurement.instrument.firmware_release_date
        else '',
        'instrument.hardware_version': measurement.instrument.hardware_version,
        'instrument.multichannel_index': measurement.instrument.multichannel_index,
        'instrument.multichannel_group': measurement.instrument.multichannel_group,
        'instrument.multichannel_id': measurement.instrument.multichannel_id,
    }

    param_attrs = {f'params.{key}': value for key, value in measurement.parameters.items()}
    attrs.update(param_attrs)

    return attrs
