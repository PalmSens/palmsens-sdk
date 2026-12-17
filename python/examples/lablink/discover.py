import asyncio

from pypalmsens import lablink

TIMEOUT = 10


async def main() -> None:
    devices = await lablink.discover(timeout=TIMEOUT)
    print(f'found {len(devices)} Lablink device(s)')

    # The keys come straight from the Lablink's mDNS TXT record.
    for device in devices:
        print(f'{device["name"]} ({device["serial"]}, Lablink {device["version"]})')
        print(f'    server:    {device["server"]}')
        print(f'    addresses: {", ".join(device["addresses"])}')

    if not devices:
        print('Discovery is mDNS. Make sure the hub has is on this subnet.')
        print('A hub in Wi-Fi hotspot mode is only reachable at http://192.168.77.1.')
        return

    # Built instance from one of the discovered addresses
    address = devices[0]['addresses'][0]
    instance = lablink.Instance(f'http://{address}')
    print(await instance.get_info())


if __name__ == '__main__':
    asyncio.run(main())
