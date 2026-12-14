from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Literal

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field
from pydantic.dataclasses import dataclass

from . import _wire

SCHEMA_VERSION = 1


def _to_isodate(v: datetime):
    """datetime -> '...Z', datetime.min -> None"""
    if v is None or getattr(v, 'year', 1) <= 1:
        return None
    if v.tzinfo is None:
        v = v.replace(tzinfo=timezone.utc)
    return v.astimezone(timezone.utc).isoformat(timespec='milliseconds').replace('+00:00', 'Z')


class LablinkInfo(BaseModel):
    """Basic information about a Lablink hub instance."""

    model_config = ConfigDict(frozen=True, extra='forbid')

    name: str
    """Display name of the hub, e.g. `"Lablink-42"`."""

    version: str = ''
    """Lablink version string."""

    special_version: str = ''
    """Special variant, empty string if none."""

    os_version: str = ''
    """Operating system running lablink."""

    model: str = ''
    """Hub hardware model designation."""

    serial_number: str = ''
    """Lablink serial number"""

    is_measuring: bool = False
    """Whether a measurement is currently running."""

    @staticmethod
    def from_wire(data: dict[str, Any]) -> LablinkInfo:
        from ._mapping import _to_lablink_info

        return _to_lablink_info(_wire.LablinkInfoResult.model_validate(data))

    @property
    def is_supported(self) -> bool:
        """Return True if this version of lablink is supported by pypalmsens."""
        from .._version import SUPPORTED

        if self.version == '0.0.0':
            # dev version
            return True
        return self.version in SUPPORTED


class InstrumentInfo(BaseModel):
    """Basic information about an Instrument."""

    model_config = ConfigDict(frozen=True, extra='forbid')

    custom_name: str | None
    default_name: str
    is_claimed: bool
    claim_owner: str | None
    is_in_error: bool
    is_measuring: bool
    model: str
    multichannel_id: str
    multichannel_index: int
    in_multichannel_group: bool

    @property
    def name(self) -> str:
        """The name of the instrument."""
        return self.custom_name or self.default_name

    @property
    def status(self) -> Literal['Idle', 'Measuring', 'Error']:
        """The current status of the instrument."""
        if self.is_in_error:
            return 'Error'
        elif self.is_measuring:
            return 'Measuring'
        else:
            return 'Idle'

    @staticmethod
    def from_wire(data: dict[str, Any]) -> InstrumentInfo:
        from ._mapping import _to_instrument_info

        return _to_instrument_info(data)


@dataclass
class MeasurementSoftwareInfo:
    version: str
    name: str = 'PyPalmSens'


@dataclass
class MeasurementMethodInfo:
    guid: str
    name: str
    created: AwareDatetime
    modified: AwareDatetime


@dataclass
class MeasurementInstrumentInfo:
    manufacturer: str
    serial_number: str
    model: str
    firmware_version: str
    firmware_release_date: datetime | None
    hardware_version: str
    multichannel_index: int
    multichannel_group: str = ''
    multichannel_id: str = ''


@dataclass
class MeasurementInfo:
    """Measurement metadata."""

    guid: str
    created: AwareDatetime
    modified: AwareDatetime
    name: str
    operator: str
    type: str
    software: MeasurementSoftwareInfo
    instrument: MeasurementInstrumentInfo
    method: MeasurementMethodInfo
    parameters: dict[str, Any] = Field(default_factory=dict)

    @staticmethod
    def from_dto(dto: _wire.MeasurementResult) -> MeasurementInfo:
        from ._mapping import _to_measurement_info

        return _to_measurement_info(dto)

    def to_attrs(self, *, data_origin: str = 'raw') -> dict[str, Any]:
        """Return Dataset.attrs-ready metadata."""
        from .._data import build_attrs

        return build_attrs(self, data_origin=data_origin)


class UserInfo(BaseModel):
    """User info."""

    name: str
    guid: str

    @classmethod
    def from_wire(cls, data: dict[str, Any]) -> UserInfo:
        guid = data['Id']
        name = data['UserName']
        return cls(name=name, guid=guid)
