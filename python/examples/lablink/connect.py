import asyncio

from pypalmsens import lablink

URL = 'http://192.168.0.123'  # or 'http://lablink.local'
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
    print(f'{len(instruments)} instrument(s) attached')
    for instrument in instruments:
        # instrument.info is the raw hub record, filled by list_instruments().
        info = instrument.info
        owner = info.get('ClaimOwnerUsername')
        claimed = f'claimed by {owner}' if info.get('IsClaimed') else 'free'
        print(
            f'{instrument.serial_number}  {info.get("Model")}  '
            f'{info.get("DefaultInstrumentName")}  {claimed}'
        )


if __name__ == '__main__':
    asyncio.run(main())
