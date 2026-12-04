"""Offline tests for how `HttpClient` turns hub answers into errors."""

from __future__ import annotations

import json

import httpx2
import pytest

from pypalmsens.lablink._client import HttpClient
from pypalmsens.lablink._errors import LablinkApiError, NoActiveMeasurementError

BASE = 'https://lablink.local/api/v1'

NOT_FOUND = {
    'exceptionMessage': {'resourceKey': 'NotFound__TheInstrumentIsNotFound'},
    'serial': 'ES4LR20B0008',
    'statusCode': 404,
}
NO_ACTIVE = {
    'exceptionMessage': {'resourceKey': 'Conflict__InstrumentNoActiveMeasurement'},
    'statusCode': 409,
}
STARTED = {'result': '0f5f2b5c-4a1e-4c6f-9b0f-7b7b0d2f1c3a', 'serial': 'ES4LR20B0009'}


def response(status: int, body: object = None, **headers: str) -> httpx2.Response:
    content = b'' if body is None else json.dumps(body).encode()
    return httpx2.Response(
        status,
        headers=headers,
        request=httpx2.Request('POST', f'{BASE}/Instruments/StartMeasurement'),
        content=content,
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


def test_answer_maps_to_an_error_class():
    http = HttpClient(BASE)
    with pytest.raises(NoActiveMeasurementError):
        http.raise_from_response(response(409, NO_ACTIVE))
    with pytest.raises(LablinkApiError, match='^ES4LR20B0008: '):
        http.raise_from_response(response(404, NOT_FOUND))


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
