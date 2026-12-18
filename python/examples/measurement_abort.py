"""Approximate accumulated charge:

Q = sum of (I * dt) over time intervals

Abort measurement when target charge reached.
"""

import asyncio

import pypalmsens as ps
from pypalmsens.data import CallbackData

method = ps.ChronoAmperometry(run_time=10, record_we_potential=True)

state = {'Q': 0.0, 'stop': False}
STOP_AT = 5e-4  # coulomb


def analyse(data: CallbackData):
    for p in data.new_datapoints():
        state['Q'] += p['y'] * 1e-6 * method.interval_time

        index = p['index']
        if index % 50 == 0:
            print(f'    point {index:4d}   Q = {state["Q"]:.3e} C')

    if state['Q'] >= STOP_AT:
        state['stop'] = True


async def main():

    async with await ps.connect_async() as mgr:
        mgr.on_curve_new_data(analyse)
        task = asyncio.create_task(mgr.measure(method))

        while not task.done():
            if state['stop']:
                print(f'>>  aborting at Q = {state["Q"]:.3e} C')
                await mgr.abort()
                break
            await asyncio.sleep(0.1)

        measurement = await task

    curve = measurement.curves[0]
    print(f'stopped after {len(curve)} points at t = {curve.max_x:.2f} s')


asyncio.run(main())
