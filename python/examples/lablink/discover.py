import asyncio

from pypalmsens import lablink

TIMEOUT = 10


async def main() -> None:
    devices = await lablink.discover(timeout=TIMEOUT)

    print(f'found {len(devices)} Lablink device(s)')
    for device in devices:
        name = device.get('name', device.get('server', '?'))
        print(f'{name} ({device.get("serial", "?")}, Lablink {device.get("version", "?")})')
        print(f'    server:    {device.get("server")}')
        print(f'    addresses: {", ".join(device.get("addresses", []))}')

    if not devices:
        print('Discovery uses mDNS, so a hub has to be on this subnet.')
        print('A hub in Wi-Fi hotspot mode is not advertised at all:')
        print('address it directly at http://192.168.77.1.')
        return

    # An Instance is built from one of the discovered addresses.
    instance = lablink.Instance(f'http://{devices[0]["addresses"][0]}')
    print(await instance.get_info())


if __name__ == '__main__':
    asyncio.run(main())
