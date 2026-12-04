"""Offline tests for how `HttpClient` turns hub answers into errors."""

from __future__ import annotations

import json

import httpx2
import pytest

from pypalmsens.lablink._client import HttpClient
from pypalmsens.lablink._errors import (
    LablinkApiError,
    LablinkClientError,
    LablinkServerError,
    NoActiveMeasurementError,
)

BASE = 'https://lablink.local/api/v1'

NOT_FOUND = {
    'exceptionMessage': {'resourceKey': 'NotFound__TheInstrumentIsNotFound'},
    'serial': 'ES4LR20B0008',
    'statusCode': 404,
}
STARTED = {'result': '0f5f2b5c-4a1e-4c6f-9b0f-7b7b0d2f1c3a', 'serial': 'ES4LR20B0009'}


def response(status: int, body: object = None, **headers: str) -> httpx2.Response:
    """A canned response; `body` is JSON-encoded unless already bytes."""
    if isinstance(body, bytes):
        content = body
    elif body is None:
        content = b''
    else:
        content = json.dumps(body).encode()

    return httpx2.Response(
        status, headers=headers, request=httpx2.Request('POST', BASE), content=content
    )


def mocked(*responses: httpx2.Response) -> HttpClient:
    """An `HttpClient` that replays `responses` instead of contacting a hub."""
    http = HttpClient(BASE)
    remaining = list(responses)
    http._client = httpx2.AsyncClient(
        base_url=BASE,
        transport=httpx2.MockTransport(handler=lambda request: remaining.pop(0)),
    )
    return http


@pytest.mark.parametrize(
    ('status', 'body', 'error', 'message'),
    [
        (
            409,
            {
                'exceptionMessage': {'resourceKey': 'Conflict__InstrumentNoActiveMeasurement'},
                'statusCode': 409,
            },
            NoActiveMeasurementError,
            'The instrument has no active measurement.',
        ),
        (
            404,
            NOT_FOUND,
            LablinkClientError,
            'ES4LR20B0008: The Instrument Is Not Found.',
        ),
        (
            404,
            {'Message': 'Measurement with ID 123 not found'},
            LablinkClientError,
            'Measurement with ID 123 not found',
        ),
        (
            400,
            {
                'title': 'One or more validation errors occurred.',
                'errors': {'Workflow': ['The Workflow field is required.']},
            },
            LablinkClientError,
            'One or more validation errors occurred.\nWorkflow: The Workflow field is required.',
        ),
        (
            422,
            {'UserName': ['The UserName field is required.']},
            LablinkClientError,
            'UserName: The UserName field is required.',
        ),
        (404, {'status': 404, 'traceId': '00-abc123'}, LablinkClientError, 'Not Found'),
        (
            500,
            b'System.InvalidOperationException: handler produced a 404 response',
            LablinkServerError,
            '500 System.InvalidOperationException: handler produced a 404 response',
        ),
    ],
)
def test_hub_answers_become_readable_errors(
    status: int, body: object, error: type[LablinkApiError], message: str
) -> None:
    http = HttpClient(BASE)
    with pytest.raises(error) as excinfo:
        http.raise_from_response(response(status, body))

    assert str(excinfo.value) == message
    assert excinfo.value.status_code == status


@pytest.mark.asyncio
async def test_multi_status_is_per_instrument():
    http = mocked(response(207, [STARTED, NOT_FOUND]), response(207, [STARTED]))
    with pytest.raises(LablinkApiError, match='ES4LR20B0008'):
        await http.post('/Instruments/StartMeasurement', json={})

    r = await http.post('/Instruments/StartMeasurement', json={})
    assert r.json() == [STARTED]


@pytest.mark.asyncio
async def test_redirect_is_an_error():
    http = mocked(response(302, None, location='http://hub/Account/Login'))
    with pytest.raises(LablinkApiError, match='redirect'):
        await http.get('/NoSuchRoute')
