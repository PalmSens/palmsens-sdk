from __future__ import annotations

import pytest
import pytest_asyncio

from pypalmsens import lablink


@pytest_asyncio.fixture(scope='module', loop_scope='module')
async def session(lablink_url: str) -> lablink.Session:
    return await lablink.Instance(lablink_url).login('test', 'test')


@pytest.mark.asyncio(loop_scope='module')
async def test_list_instruments(session: lablink.Session):
    instruments = await session.list_instruments()

    assert instruments
    assert all(instrument.serial_number for instrument in instruments)
    assert all(instrument.info['Model'] for instrument in instruments)


@pytest.mark.asyncio(loop_scope='module')
async def test_instrument_reads(session: lablink.Session):
    instrument, *_ = await session.list_instruments()

    assert isinstance(await instrument.get_info(), dict)
    assert isinstance(await instrument.get_capabilities(), dict)
    assert isinstance(await instrument.get_configuration(), dict)
    assert isinstance(await instrument.get_state(), dict)


@pytest.mark.asyncio(loop_scope='module')
async def test_signalr_urls(session: lablink.Session):
    instrument, *_ = await session.list_instruments()

    session_url = session.get_signalr_url()
    instrument_url = instrument.get_signalr_url()

    assert session_url.startswith('http')
    assert '/hub' in session_url
    assert instrument_url.startswith('http')
    assert 'instrumentId' in instrument_url
