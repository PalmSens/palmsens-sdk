import asyncio

import pypalmsens as ps
from pypalmsens import lablink

URL = 'http://192.168.0.123'  # or 'http://lablink.local'
USERNAME = 'test'
PASSWORD = 'test'

METHOD = ps.ChronoAmperometry(
    interval_time=0.05,
    potential=0.5,
    run_time=2.0,
    current_range={'min': '100nA', 'max': '100uA'},
)


async def main() -> None:
    instance = lablink.Instance(URL)
    await instance.get_info()
    session = await instance.login(USERNAME, PASSWORD)

    # On a multichannel device every channel is an instrument of its own.
    instruments = await session.list_instruments()
    print(f'measuring on {len(instruments)} instrument(s)')

    # One call claims all of them, one call starts all measurements.
    async with session.claim(instruments) as claims:
        jobs = await claims.start_measurement(method=METHOD)
        # Awaiting waits for every channel, and keeps failures per instrument:
        # an instrument that refuses the method does not abort the others.
        results = await jobs

    ok = [r for r in results if not isinstance(r, BaseException)]
    for failure in (r for r in results if isinstance(r, BaseException)):
        print(f'a measurement failed: {failure!r}')

    data = await session.get_measurements_data(ok)
    for measurement, dataset in zip(ok, data):
        current = dataset['measured_current'].values
        print(f'{measurement.guid}  {dict(dataset.sizes)}  last current {current[-1]:.4g} A')


if __name__ == '__main__':
    asyncio.run(main())
