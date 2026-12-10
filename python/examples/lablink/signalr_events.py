"""Print the SignalR events of a Lablink measurement.

Set LABLINK_URL to your Lablink server before running.
"""

from __future__ import annotations

import asyncio
import os

from signalrcore.aio.aio_hub_connection_builder import AIOHubConnectionBuilder

import pypalmsens as ps
from pypalmsens import lablink

BASE_URL = os.environ.get('LABLINK_URL', 'http://127.0.0.1:5000')

EVENTS = (
    'ReceiveMeasurementStarted',
    'ReceiveMeasurementPaused',
    'ReceiveMeasurementFinished',
    'ReceiveMeasurementAborted',
    'ReceiveMeasurementStage',
    'ReceiveOCPDetermined',
    'ReceiveDataSetStarted',
    'ReceiveDataSetFinished',
    'ReceiveData',
    'ReceiveNotification',
)


def make_handler(name: str):
    async def handler(args: list) -> None:
        print(f'{name}: {args}')

    return handler


async def main() -> None:
    instance = lablink.Instance(BASE_URL)
    session = await instance.login('test', 'test')
    instrument, *_ = await session.list_instruments()

    url = await instrument.get_signalr_url()
    headers = {'Authorization': f'Bearer {session.token}'}

    hub = AIOHubConnectionBuilder().with_url(url, options={'headers': headers}).build()
    for event in EVENTS:
        hub.on(event, make_handler(event))

    await hub.start()
    print(f'connected to {url}')

    method = ps.ChronoAmperometry(
        interval_time=0.05,
        potential=0.5,
        run_time=2.0,
        current_range={'min': '100nA', 'max': '100uA'},
    )

    async with await instrument.claim() as claim:
        job = await claim.start_measurement(method=method)
        measurement = await job

    await hub.stop()

    print(measurement)
    data = await measurement.get_data()
    print(data)


if __name__ == '__main__':
    asyncio.run(main())
