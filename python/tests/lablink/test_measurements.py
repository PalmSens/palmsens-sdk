from __future__ import annotations

import pytest
import pytest_asyncio

import pypalmsens as ps
from pypalmsens import lablink
from pypalmsens.lablink import LablinkServerError


@pytest_asyncio.fixture(scope='module', loop_scope='module')
async def session(lablink_url: str) -> lablink.Session:
    return await lablink.Instance(lablink_url).login('test', 'test')


@pytest.mark.asyncio(loop_scope='module')
async def test_run_and_get_data(session: lablink.Session):
    instruments = await session.list_instruments()
    instrument, *_ = instruments
    method = ps.ChronoAmperometry(run_time=0.1, interval_time=0.01)

    async with instrument.claim() as claim:
        job = await claim.start_measurement(method=method)
        measurement = await job

    assert job.is_finished
    assert job.guid == measurement.guid
    assert job.serial_number == instrument.serial_number

    data = await measurement.get_data()
    assert sum(data.sizes.values()) > 0


@pytest.mark.asyncio(loop_scope='module')
async def test_run_and_delete(session: lablink.Session):
    instruments = await session.list_instruments()
    instrument, *_ = instruments
    method = ps.ChronoAmperometry(run_time=0.1, interval_time=0.01)

    async with instrument.claim() as claim:
        job = await claim.start_measurement(method=method)
        measurement = await job

    info = await measurement.get_info()
    assert info.guid == measurement.guid

    await measurement.delete()

    guids = {item.guid for item in await session.list_measurements()}
    assert measurement.guid not in guids

    with pytest.raises(LablinkServerError):
        info = await measurement.get_info()

    with pytest.raises(LablinkServerError):
        await session.get_measurement_info(measurement.guid)


@pytest.mark.asyncio(loop_scope='module')
async def test_delete_measurements(session: lablink.Session):
    instruments = await session.list_instruments()
    instrument, *_ = instruments
    method = ps.ChronoAmperometry(run_time=0.1, interval_time=0.01)

    async with instrument.claim() as claim:
        job = await claim.start_measurement(method=method)
        measurement = await job

    await session.delete_measurements([measurement])

    guids = {item.guid for item in await session.list_measurements()}
    assert measurement.guid not in guids

    with pytest.raises(LablinkServerError):
        _ = await session.get_measurements_data([measurement])


@pytest.mark.asyncio(loop_scope='module')
async def test_get_measurement_info(session: lablink.Session):
    measurements = await session.list_measurements()
    if not measurements:
        pytest.skip('no stored measurements on this instance')

    ref, *_ = measurements
    info = await ref.get_info()

    assert info.guid == ref.guid


@pytest.mark.asyncio(loop_scope='module')
async def test_get_measurement_data(session: lablink.Session):
    measurements = await session.list_measurements()
    if not measurements:
        pytest.skip('no stored measurements on this instance')

    ref, *_ = measurements

    data1 = await ref.get_data()
    data2 = await session.get_measurement_data(ref)

    assert data1.attrs['measurement.id'] == ref.guid
    assert data2.attrs['measurement.id'] == ref.guid
