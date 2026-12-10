from __future__ import annotations

import pytest
import pytest_asyncio

import pypalmsens as ps
from pypalmsens import lablink


@pytest_asyncio.fixture(scope='module', loop_scope='module')
async def session(lablink_url: str) -> lablink.Session:
    return await lablink.Instance(lablink_url).login('test', 'test')


@pytest.mark.asyncio(loop_scope='module')
async def test_claim_batch_and_run(session: lablink.Session):
    instruments = await session.list_instruments()
    method = ps.ChronoAmperometry(run_time=0.1, interval_time=0.01)

    async with session.claim(instruments) as claims:
        jobs = await claims.start_measurement(method=method)
        measurements = await jobs

    assert measurements
    assert jobs.is_finished
    assert set(jobs.guids) == {measurement.guid for measurement in measurements}
    assert jobs.serial_numbers == tuple(instrument.serial_number for instrument in instruments)
    assert len(jobs.claims) == len(instruments)
