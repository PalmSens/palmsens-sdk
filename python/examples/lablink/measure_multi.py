import asyncio

import pypalmsens as ps
from pypalmsens import lablink

URL = 'http://192.168.0.123'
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
    session = await instance.login(USERNAME, PASSWORD)

    # On a multichannel device every channel is an instrument of its own
    instruments = await session.list_instruments()
    print(f'measuring on {len(instruments)} instrument(s)')

    # claim all instruments in one call
    async with session.claim(instruments) as claims:
        jobs = await claims.start_measurement(method=METHOD)

        # Awaiting waits for every channel, and keeps failures per instrument:
        results = await jobs

    # Leaving the block releases all claims

    measurements = [r for r in results if isinstance(r, lablink.Measurement)]
    failures = [r for r in results if isinstance(r, BaseException)]
    for failure in failures:
        print(f'a measurement failed: {failure!r}')

    data = await session.get_measurements_data(measurements)
    for measurement, dataset in zip(measurements, data):
        points = dataset.sizes['time_rel']
        current = dataset['measured_current'].values[-1]
        print(f'{measurement.guid}: {points} points - last current {current:.4g} A')


if __name__ == '__main__':
    asyncio.run(main())
