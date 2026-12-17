import asyncio

import xarray as xr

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
    session = await instance.login(USERNAME, PASSWORD)

    # Everything run through Lablink is stored on the hub, also by other users.
    measurements = await session.list_measurements()
    print(f'{len(measurements)} stored measurements')
    for measurement in measurements[:5]:
        info = await measurement.get_info()
        print(f'{info.guid}  {info.created:%Y-%m-%d %H:%M}  {info.name}  by {info.operator}')

    # Store a measurement of our own, so we can fetch and delete it safely.
    instrument, *_ = await session.list_instruments()
    async with await instrument.claim() as claim:
        job = await claim.start_measurement(method=METHOD)
        measurement = await job
    print(f'created {measurement.guid}')

    # A GUID is enough to look a measurement up again, also after reconnecting.
    measurement = await session.get_measurement(measurement.guid)

    # The reference carries metadata only; get_data() fetches the dataset.
    data = await measurement.get_data()
    print(data)
    print('columns:', ', '.join(data.data_vars))
    print('method:', data.attrs.get('method.name'), 'on', data.attrs.get('instrument.model'))
    print('units:', data['measured_current'].attrs['units'])

    # Select a subset by index, or by a label on the dimension coordinate.
    print(data.isel(time_rel=slice(0, 3)))
    print('between 0.5 and 1.5 s:', data.sel(time_rel=slice(0.5, 1.5)).sizes)

    # netCDF is the recommended serialisation format for a dataset.
    path = 'measurement.nc'
    data.to_netcdf(path)
    print('reloaded:', xr.load_dataset(path).sizes)

    # Delete when you are done; session.delete_measurements([...]) deletes a list.
    await measurement.delete()
    print(f'{len(await session.list_measurements())} measurements left')


if __name__ == '__main__':
    asyncio.run(main())
