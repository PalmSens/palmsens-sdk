"""Lablink API error handling."""

from __future__ import annotations

import re
from collections.abc import Mapping
from typing import Any

_WORD_BOUNDARY = re.compile(r'(?<=[a-z0-9])(?=[A-Z])|(?<=[A-Z])(?=[A-Z][a-z])')


def humanize(resource_key: str) -> str:
    """Generate readable messages from a resource key.

    'NotFound__TheInstrumentIsNotFound' -> 'The Instrument Is Not Found.'
    """
    _, name = resource_key.split('__')
    words = _WORD_BOUNDARY.sub(' ', name or resource_key).split()
    sentence = ' '.join(words)
    return sentence[0].upper() + sentence[1:] + '.'


class LablinkApiError(ConnectionError):
    """Base class for errors returned by the Lablink API.

    Also covers errors withotu a status code (e.g. malformed responses)."""

    def __init__(
        self,
        message: str,
        *,
        status_code: int | None = None,
        resource_key: str | None = None,
        dictionary: str | None = None,
        serial_number: str | None = None,
        parameters: list[Any] | None = None,
        response: Any = None,
    ) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.resource_key = resource_key
        self.dictionary = dictionary
        self.serial_number = serial_number
        self.parameters = parameters or []
        self.response = response


class NoActiveMeasurementError(LablinkApiError):
    """The instrument has no active measurement.

    For example, pausing, resuming, or aborting one that never started.
    """


class LablinkClientError(LablinkApiError):
    """4xx client error.

    The request is invalid (bad credentials, unknown instrument, ...).
    """


class LablinkServerError(LablinkApiError):
    """5xx server error.

    The server failed to process the request.
    """


_CUSTOM_MESSAGES: dict[str, str] = {
    'Conflict__InstrumentNoActiveMeasurement': 'The instrument has no active measurement.',
}

_EXCEPTION_MAPPING: dict[str, type[LablinkApiError]] = {
    'Conflict__InstrumentNoActiveMeasurement': NoActiveMeasurementError,
}


def classify(status_code: int | None) -> type[LablinkApiError]:
    """Error class matching an HTTP status code."""
    if status_code is None:
        return LablinkApiError
    if 400 <= status_code < 500:
        return LablinkClientError
    if status_code >= 500:
        return LablinkServerError
    return LablinkApiError


def build_error(data: Mapping[str, Any]) -> LablinkApiError:
    exc = data.get('exceptionMessage', {})
    key = exc.get('resourceKey')
    status_code = data.get('statusCode')
    dictionary = exc.get('resourceDictionaryName') or ''
    _, _, dictionary_name = dictionary.rpartition('.')

    try:
        cls = _EXCEPTION_MAPPING[key]
    except KeyError:
        cls = classify(status_code)

    try:
        message = _CUSTOM_MESSAGES[key]
    except KeyError:
        message = humanize(key)

    params = exc.get('parameters')
    if params:
        message += f' ({", ".join(map(str, params))})'

    serial = data.get('serial')
    if serial:
        message = f'{serial}: {message}'

    return cls(
        message,
        status_code=status_code,
        resource_key=key,
        dictionary=dictionary_name or None,
        serial_number=serial,
        parameters=params,
        response=data,
    )
