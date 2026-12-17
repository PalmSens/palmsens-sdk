import asyncio

import pypalmsens as ps
from pypalmsens import lablink

URL = 'http://192.168.0.123'
USERNAME = 'test'
PASSWORD = 'test'

METHOD = ps.ChronoAmperometry(
    interval_time=0.1,
    potential=0.5,
    run_time=10.0,
    current_range={'min': '100nA', 'max': '100uA'},
)


async def main() -> None:
    instance = lablink.Instance(URL)
    session = await instance.login(USERNAME, PASSWORD)

    instrument, *_ = await session.list_instruments()

    async with await instrument.claim() as claim:
        job = await claim.start_measurement(method=METHOD)

        await asyncio.sleep(2)
        await job.pause()
        print('paused')

        await asyncio.sleep(2)
        await job.resume()
        print('resumed')

        await asyncio.sleep(2)
        await job.abort()
        print(f'aborted job: {job.guid}')

    # Aborting does not discard the data
    # Everything recorded so far is stored
    # Use the job's GUID to recover the data.
    measurement = await session.get_measurement(job.guid)
    data = await measurement.get_data()
    points = data.sizes['time_rel']

    print(f'\n{points} points recorded before aborting\n')
    print(data)


if __name__ == '__main__':
    asyncio.run(main())
