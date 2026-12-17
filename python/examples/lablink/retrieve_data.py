import asyncio

import xarray as xr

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

    # List all measurements stored on Lablink, also by other users
    measurements = await session.list_measurements()

    last_n = 5
    print(f'{len(measurements)} stored measurements, showing last {last_n}:')

    for measurement in measurements[:5]:
        info = await measurement.get_info()
        print(
            f'    {info.guid}: {info.created:%Y-%m-%d %H:%M} -> {info.name} by {info.operator}'
        )

    # Start a new measurement
    instrument, *_ = await session.list_instruments()
    async with await instrument.claim() as claim:
        job = await claim.start_measurement(method=METHOD)
        measurement = await job

    print(f'\ncreated {measurement.guid}')

    # The GUID uniquely identifies a measurement stored on Lablink
    measurement = await session.get_measurement(measurement.guid)

    # The reference carries metadata only
    # `get_data()` fetches the dataset
    data = await measurement.get_data()
    print('columns:', ', '.join(data.data_vars))
    # Metadata are stored on .attrs
    print(f'method: {data.attrs["method.name"]} on {data.attrs["instrument.model"]}')
    units = data['measured_current'].attrs['units']

    # Select a subset by index or data point
    first_3_points = data.isel(time_rel=slice(0, 3))
    print(
        f'\nfirst 3 measured currents in {units}: {first_3_points["measured_current"].values}'
    )
    middle = data.sel(time_rel=slice(0.5, 1.5))  # middle section
    print(f'points between 0.5 and 1.5 s: {len(middle["time_rel"])}')

    # netCDF is the recommended serialisation format for a dataset
    path = 'measurement.nc'
    data.to_netcdf(path)
    reloaded = xr.load_dataset(path)
    print(f'\nreloaded {len(reloaded["time_rel"])} points from {path}')

    # Delete when you are done
    # session.delete_measurements([...]) deletes a list of measurements
    await measurement.delete()
    print(f'\ndeleted {measurement.guid}')
    left = await session.list_measurements()
    print(f'{len(left)} measurements left')


if __name__ == '__main__':
    asyncio.run(main())
