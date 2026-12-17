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

    instrument, *_ = await session.list_instruments()

    # A claim reserves the instrument for this session.
    async with await instrument.claim() as claim:
        job = await claim.start_measurement(method=METHOD)
        # start_measurement() returns immediately: the hub runs the measurement.
        # Await the job to wait for the result.
        measurement = await job
    # Leaving the block releases the claim.

    print(measurement)
    info = await measurement.get_info()
    print(f'{info.name} by {info.operator} on {info.instrument.serial_number}')

    data = await measurement.get_data()
    print(data)
    print('columns:', ', '.join(data.data_vars))
    print('method:', data.attrs.get('method.name'), 'on', data.attrs.get('instrument.model'))


if __name__ == '__main__':
    asyncio.run(main())
