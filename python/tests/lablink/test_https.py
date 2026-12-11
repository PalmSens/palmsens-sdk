from __future__ import annotations

import ssl

import httpx2
import pytest

from pypalmsens.lablink._client import HttpClient


async def _get_info(base_url: str) -> httpx2.Response:
    client = HttpClient(f'{base_url.rstrip("/")}/api/v1')
    try:
        return await client.get('/Home/GetInfo')
    finally:
        await client.close()


@pytest.mark.asyncio
async def test_http(lablink_url: str):
    response = await _get_info(lablink_url)

    assert response.is_success
    assert response.json()


@pytest.mark.asyncio
async def test_https(lablink_url: str):
    """Try the https path using the bundled lablink CA
    and `lablink.local` SNI."""
    https_url = f'https://{lablink_url.split("://", 1)[-1]}'
    try:
        response = await _get_info(https_url)
    except (httpx2.ConnectError, ssl.SSLError, OSError):
        pytest.skip('lablink does not serve TLS')

    assert response.is_success
    assert response.json()
