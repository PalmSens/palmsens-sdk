"""Online tests for `Session.get_measurement`. Needs a running lablink server."""

from __future__ import annotations

from uuid import uuid4

import pytest
import pytest_asyncio

from pypalmsens import lablink
from pypalmsens.lablink._errors import LablinkApiError


@pytest_asyncio.fixture
async def session(lablink_url: str) -> lablink.Session:
    return await lablink.Instance(lablink_url).login('test', 'test')


@pytest.mark.asyncio
async def test_get_measurement_by_guid(session):
    stored, *_ = await session.list_measurements()

    measurement = await session.get_measurement(stored.guid)

    assert measurement.guid == stored.guid
    assert measurement.info is not None
    assert measurement.info.guid == stored.guid

    data = await measurement.get_data()
    assert data.attrs['measurement.id'] == stored.guid


@pytest.mark.asyncio
async def test_get_measurement_reattach(session):
    stored, *_ = await session.list_measurements()
    detached = lablink.Measurement(stored.guid)

    with pytest.raises(ConnectionError):
        _ = await detached.get_data()

    attached = await session.get_measurement(detached)
    assert attached.info is not None
    assert await attached.get_data() is not None


@pytest.mark.skip(reason='Lablink 1.2 crashes on an unknown measurement GUID')
@pytest.mark.asyncio
async def test_get_measurement_unknown_guid(session):
    with pytest.raises(LablinkApiError):
        await session.get_measurement(str(uuid4()))
