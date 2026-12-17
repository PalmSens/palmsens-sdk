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

    instrument, *_ = await session.list_instruments()

    # A claim reserves the instrument for this session
    async with await instrument.claim() as claim:
        job = await claim.start_measurement(method=METHOD)

        # Await the job to wait for the result
        measurement = await job

    # Leaving the block releases the claim

    print(measurement)
    info = await measurement.get_info()
    print(f'\n{info.name} by {info.operator} on {info.instrument.serial_number}')

    data = await measurement.get_data()
    points = data.sizes['time_rel']

    print(f'\n{points} points recorded')
    print('\nvariables:', ', '.join(data.data_vars))

    # Access measurement metadata on data.attrs
    print(f'method: {data.attrs["method.name"]} on {data.attrs["instrument.model"]}')


if __name__ == '__main__':
    asyncio.run(main())
