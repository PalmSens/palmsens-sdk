import asyncio

from pypalmsens import lablink

URL = 'http://192.168.0.123'
USERNAME = 'test'
PASSWORD = 'test'


async def main() -> None:
    instance = lablink.Instance(URL)

    hub_info = await instance.get_info()
    print(f'name:          {hub_info.name}')
    print(f'model:         {hub_info.model}')
    print(f'Lablink:       {hub_info.version}')
    print(f'serial number: {hub_info.serial_number}')

    session = await instance.login(USERNAME, PASSWORD)

    instruments = await session.list_instruments()
    print(f'\n{len(instruments)} instrument(s) attached\n')

    for instrument in instruments:
        info = instrument.info

        # None while the instrument is free
        owner = info.get('ClaimOwnerUsername')
        status = f'claimed by {owner}' if owner else 'free'

        print(
            f'{instrument.serial_number}  {info["Model"]}  '
            f'{info["DefaultInstrumentName"]}  {status}'
        )

        state = await instrument.get_state()
        current = state['measuredCurrent']
        current_range = state['measuredCurrentRange']
        potential = state['measuredPotential']

        print(f'    I = {current:.4g} A ({current_range} range), E = {potential:.4g} V')


if __name__ == '__main__':
    asyncio.run(main())
