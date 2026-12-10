"""Connect, manage, and start measurements on Lablink instances."""

from __future__ import annotations

import importlib.util

_REQUIRED = ('packaging', 'xarray', 'zeroconf')
missing = [dep for dep in _REQUIRED if importlib.util.find_spec(dep) is None]
if missing:
    exc = ImportError(f'pypalmsens.lablink requires: {", ".join(missing)}')
    exc.add_note('\nInstall the extra: pip install "pypalmsens[lablink]"')
    raise exc

from ._discover import discover
from ._errors import (
    LablinkApiError,
    LablinkClientError,
    LablinkServerError,
    NoActiveMeasurementError,
)
from ._instance import Instance
from ._instrument import Instrument, InstrumentClaim, InstrumentClaimBatch
from ._measurement import Measurement, MeasurementJob, MeasurementJobBatch
from ._session import Session
from ._signalr import MeasurementStage, NotificationLevel, ReadingStatus, TimingStatus
from ._version import SUPPORTED

__all__ = [
    'SUPPORTED',
    'Instance',
    'Instrument',
    'InstrumentClaim',
    'InstrumentClaimBatch',
    'LablinkApiError',
    'LablinkClientError',
    'LablinkServerError',
    'Measurement',
    'MeasurementJob',
    'MeasurementJobBatch',
    'MeasurementStage',
    'NoActiveMeasurementError',
    'NotificationLevel',
    'ReadingStatus',
    'Session',
    'TimingStatus',
    'discover',
]
