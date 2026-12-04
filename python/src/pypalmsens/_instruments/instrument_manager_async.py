from __future__ import annotations

import asyncio
import sys
import time
from collections.abc import AsyncGenerator, Coroutine
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any, Literal

import clr
import PalmSens
from PalmSens import Comm as PSComm
from typing_extensions import override

from .._converters import (
    cr_enum_to_string,
    cr_string_to_enum,
    pr_enum_to_string,
    pr_string_to_enum,
    single_to_double,
)
from .._types import (
    AllowedCurrentRanges,
    AllowedMuxModels,
    AllowedPotentialRanges,
    MethodTypeCompatible,
)
from ..data import Measurement
from .callback import Callback, CallbackEIS, CallbackStatus, Status
from .capabilities_mixin import CapabilitiesMixin
from .comm_protocol_async import CommProtocolAsync
from .events_mixin import EventsMixin
from .gpio_async import GPIOAsync
from .instrument import Instrument, discover_async
from .measurement_manager_async import MeasurementManagerAsync
from .shared import firmware_warning, wrap_task

WINDOWS = sys.platform == 'win32'
LINUX = not WINDOWS


async def connect_async(
    instrument: None | Instrument = None,
) -> InstrumentManagerAsync:
    """Async connect to instrument and return `InstrumentManagerAsync`.

    Connects to any plugged-in PalmSens USB device.
    Error if multiple devices are plugged-in.

    Parameters
    ----------
    instrument : Instrument, optional
        Connect to a specific instrument.
        Use `pypalmsens.discover_async()` to discover instruments.

    Returns
    -------
    manager : InstrumentManagerAsync
        Return instance of `InstrumentManagerAsync` connected to the given instrument.
    """
    if not instrument:
        available_instruments = await discover_async(ignore_errors=True)

        if not available_instruments:
            raise ConnectionError('No instruments were discovered.')

        if len(available_instruments) > 1:
            raise ConnectionError('More than one device discovered.')

        [instrument] = available_instruments

    manager = InstrumentManagerAsync(instrument)
    await manager.connect()
    return manager


async def measure_async(
    method: MethodTypeCompatible,
    instrument: None | Instrument = None,
    callback: Callback | CallbackEIS | None = None,
) -> Measurement:
    """Run measurement async.

    Executes the given method on any plugged-in PalmSens USB device.
    Error if multiple devices are plugged-in.

    Parameters
    ----------
    instrument : Instrument, optional
        Connect to and meassure on a specific instrument.
        Use [pypalmsens.discover_async][] to discover instruments.
    callback: Callback | CallbackEIS, optional
        If specified, call this function on every new set of data points.
        New data points are batched, and contain all points since the last
        time it was called. Each point is an instance of `ps.data.CallbackData`
        for non-impedimetric or `ps.data.CallbackDataEIS`
        for impedimetric measurments.

    Returns
    -------
    measurement : Measurement
        Finished measurement.
    """
    async with await connect_async(instrument=instrument) as manager:
        measurement = await manager.measure(method, callback=callback)

    assert measurement

    return measurement


class InstrumentManagerAsync(CapabilitiesMixin, EventsMixin):
    """Asynchronous instrument manager for PalmSens instruments.

    Parameters
    ----------
    instrument: Instrument
        Instrument to connect to, use `discover()` to find connected instruments.
    """

    def __init__(self, instrument: Instrument):
        super().__init__()

        self.instrument: Instrument = instrument
        """Instrument being managed by this class."""

        self.gpio: GPIOAsync = GPIOAsync(self)
        """High-level GPIO interface."""

        self._comm: PSComm.CommManager
        self._status_callback: CallbackStatus
        self._loop: asyncio.AbstractEventLoop

    @override
    def __repr__(self):
        return f"{type(self).__name__}('{self.instrument.id}', connected={self.is_connected()})"

    async def __aenter__(self):
        if not self.is_connected():
            await self.connect()
        return self

    async def __aexit__(self, exc_type, exc_value, traceback):
        await self.disconnect()

    def is_measuring(self) -> bool:
        """Return True if device is measuring."""
        return self._comm.State == PSComm.CommManager.DeviceState.Measurement

    @asynccontextmanager
    async def _lock(self) -> AsyncGenerator[PSComm.CommManager]:
        self.ensure_connection()

        await wrap_task(self._comm.ClientConnection.Semaphore.WaitAsync())

        try:
            yield self._comm
        finally:
            if self._comm.ClientConnection.Semaphore.CurrentCount == 0:
                _ = self._comm.ClientConnection.Semaphore.Release()

    def is_connected(self) -> bool:
        """Return True if an instrument connection exists."""
        return hasattr(self, '_comm')

    def ensure_connection(self):
        """Raises connection error if the instrument is not connected."""
        if not self.is_connected():
            raise ConnectionError('Not connected to an instrument')

    async def connect(self) -> None:
        """Connect to instrument."""
        if self.is_connected():
            return

        self._comm = await self.instrument._connect_async()

        # Disable idle messages to improve response time and reduce noise
        await wrap_task(self._comm.SetStatusWhenIdleAsync(False))

        firmware_warning(self._comm.Capabilities)

    def status(self) -> Status:
        """Get status.

        Sets device 'StatusWhenIdle' flag on device, which tells it
        to periodically send an updated status message.
        """
        self.ensure_connection()

        if not self._comm.StatusWhenIdle:
            self._comm.StatusWhenIdle = True

            while not (status := self._comm.get_Status()):
                time.sleep(0.1)

        else:
            status = self._comm.get_Status()

        return Status(
            status,
            device_state=str(self._comm.get_State()),  # type:ignore
        )

    async def get_mode(self) -> Literal['galvanostatic', 'potentiostatic', 'undefined']:
        """Get active measurement mode of the instrument.

        Returns
        -------
        mode : str
            One of 'potentiostatic', 'galvanostatic', or 'undefined'
        """
        async with self._lock():
            mode: PSComm.EnumMode = await wrap_task(self._comm.GetModeAsync())

        if mode == PSComm.EnumMode.Potentiostatic:
            return 'potentiostatic'
        elif mode == PSComm.EnumMode.Galvanostatic:
            return 'galvanostatic'
        else:
            return 'undefined'

    async def set_mode(self, mode: Literal['galvanostatic', 'potentiostatic']):
        """Set active measurement mode of the instrument.

        Parameters
        -------
        mode : str
            One of 'potentiostatic' or 'galvanostatic'.
        """
        if mode == 'galvanostatic':
            _mode = PSComm.EnumMode.Galvanostatic
        elif mode == 'potentiostatic':
            _mode = PSComm.EnumMode.Potentiostatic
        else:
            raise ValueError("Must be one of 'galvanostatic', 'potentiostatic'")

        async with self._lock():
            mode = await wrap_task(self._comm.SetModeAsync(_mode))

    async def set_cell(self, cell_on: bool) -> None:
        """Turn the cell on or off.

        Parameters
        ----------
        cell_on : bool
            If true, turn on the cell
        """
        async with self._lock():
            await wrap_task(self._comm.SetCellOnAsync(cell_on))

    async def is_cell_on(self) -> bool:
        """Get cell status.

        Returns
        -------
        cell_on : bool
            Return true if the cell is on
        """
        async with self._lock():
            cell_on: bool = await wrap_task(self._comm.GetCellOnAsync())

        return cell_on

    async def read_current(self) -> float:
        """Read the current in µA.

        Returns
        -------
        current : float
            Current in µA.
        """
        async with self._lock():
            current: float = await wrap_task(self._comm.GetCurrentAsync())

        return single_to_double(current)

    async def set_current(self, current: float):
        """Set the current in µA.

        The instrument will be switched to 'galvanostatic' mode,
        if this is not the active measurement mode.

        Parameters
        ----------
        current : float
            Current in µA.
        """
        async with self._lock():
            await wrap_task(self._comm.SetCurrentAsync(current))

    async def get_current_range(self) -> AllowedCurrentRanges:
        """Get the current range for the cell.

        Returns
        -------
        current_range: AllowedCurrentRanges
        """
        async with self._lock():
            value: PalmSens.CurrentRange = await wrap_task(self._comm.GetCurrentRangeAsync())

        return cr_enum_to_string(value)

    async def set_current_range(self, current_range: AllowedCurrentRanges):
        """Set the current range for the cell.

        Parameters
        ----------
        current_range: AllowedCurrentRanges
            Set the current range as a string.
            See [pypalmsens.types.AllowedCurrentRanges][] for options.
        """
        async with self._lock():
            await wrap_task(self._comm.SetCurrentRangeAsync(cr_string_to_enum(current_range)))

    async def read_potential(self) -> float:
        """Read the potential in V.

        Returns
        -------
        potential : float
            Potential in V.
        """

        async with self._lock():
            potential: float = await wrap_task(self._comm.GetPotentialAsync())

        return single_to_double(potential)

    async def set_potential(self, potential: float) -> None:
        """Set the potential of the cell.

        The instrument will be switched to 'potentiostatic' mode,
        if this is not the active measurement mode.

        Parameters
        ----------
        potential : float
            Potential in V
        """
        async with self._lock():
            await wrap_task(self._comm.SetPotentialAsync(potential))

    async def get_potential_range(self) -> AllowedPotentialRanges:
        """Get the potential range for the cell.

        Returns
        -------
        potential_range: AllowedPotentialRanges
        """
        async with self._lock():
            # no such api: self._comm.GetPotentialRangeAsync()
            return pr_enum_to_string(self._comm.PotentialRange)

    async def set_potential_range(self, potential_range: AllowedPotentialRanges):
        """Set the potential range for the cell.

        Parameters
        ----------
        potential_range: AllowedPotentialRanges
            Set the potential range as a string.
            See `pypalmsens.settings.AllowedPotentialRanges` for options.
        """
        async with self._lock():
            await wrap_task(
                self._comm.SetPotentialRangeAsync(pr_string_to_enum(potential_range))
            )

    async def get_instrument_serial(self) -> str:
        """Return instrument serial number.

        Returns
        -------
        serial : str
            Instrument serial.
        """
        async with self._lock():
            serial: PalmSens.Comm.DeviceSerialV3 = await wrap_task(
                self._comm.GetDeviceSerialAsync()
            )

        return serial.ToString()

    async def measure(
        self,
        method: MethodTypeCompatible,
        *,
        callback: Callback | CallbackEIS | None = None,
        stream: Path | str | None = None,
        sync_event: asyncio.Event | None = None,
    ):
        """Start measurement using given method parameters.

        Parameters
        ----------
        method: MethodType
            Method parameters for measurement.
        callback: Callback, optional
            If specified, call this function on every new set of data points.
            New data points are batched, and contain all points since the last
            time it was called. Each point is an instance of `ps.data.CallbackData`
            for non-impedimetric or `ps.data.CallbackDataEIS`.
            for impedimetric measurments.
        stream: Path | str | None
            If defined, stream data directly to this file in JSON Lines text format
            (https://jsonlines.org). This option is useful for long-term measurements.
            In case of a PC crash or power outage, the most recent measurement data will
            still be available.
        sync_event: asyncio.Event
            Event for hardware synchronization. Do not use directly.
            Instead, initiate hardware sync via `InstrumentPoolAsync.measure()`.
        """
        self.ensure_connection()
        self.validate_method(method)  # type: ignore

        measurement_manager = MeasurementManagerAsync(comm=self._comm)

        return await measurement_manager.measure(
            method,
            callback=callback,
            stream=stream,
            sync_event=sync_event,
            listeners=self._listeners,
        )

    def _initiate_hardware_sync_follower_channel(
        self,
        **kwargs,
    ) -> tuple[Coroutine[Any, Any, bool], asyncio.Future[Measurement]]:
        """Initiate hardware sync follower channel.

        Parameters
        ----------
        **kwargs
            There keyword arguments are passed to the measure function.

        Returns
        -------
        tuple[event, future]
            Activate the event to start the measurement.
            The second item is a future that contains the data once the measurement is finished.
        """
        self.ensure_connection()

        # Create event for hardware synchronization
        sync_event = asyncio.Event()
        measurement_future: asyncio.Future[Measurement] = asyncio.Future()

        async def start_measurement(
            *,
            manager: InstrumentManagerAsync,
            sync_event: asyncio.Event,
            measurement_future: asyncio.Future[Measurement],
            **kwargs,
        ):
            measurement = await manager.measure(
                sync_event=sync_event,
                **kwargs,
            )
            measurement_future.set_result(measurement)

        _ = asyncio.run_coroutine_threadsafe(
            start_measurement(
                manager=self,
                sync_event=sync_event,
                measurement_future=measurement_future,
                **kwargs,
            ),
            asyncio.get_running_loop(),
        )

        return sync_event.wait(), measurement_future

    async def wait_digital_trigger(self, wait_for_high: bool) -> None:
        """Wait for digital trigger.

        Parameters
        ----------
        wait_for_high: bool
            Wait for digital line high before starting
        """
        async with self._lock():
            while True:
                if await wrap_task(self._comm.DigitalLineD0Async()) == wait_for_high:
                    break
                await asyncio.sleep(0.05)

    async def abort(self) -> None:
        """Abort measurement."""
        async with self._lock():
            await wrap_task(self._comm.AbortAsync())

    async def query(self, command: str, delay: float | None = None) -> str:
        """Send a command using the communication protocol and return its response.

        This is a method for direct communication with the instrument.
        It writes the command to the device, waits for completion,
        reads the full response, and returns it as a string.

        For commands that run for a long time (e.g. scripts), this
        method will block until the script completes or times out.

        See also [pypalmsens.CommProtocolAsync][].

        Parameters
        ----------
        command : str
            The command to send (e.g., 'i' to get the serial number).
            If `command` does not end with `'\\n'`, one is automatically added.
        delay : float, optional
            Pause (in seconds) between read attempts. Defaults to `self.delay`.

        Returns
        -------
        response : str
            The complete response from the device.
        """
        if not isinstance(self._comm.ClientConnection, PalmSens.Comm.ClientConnectionMS):
            raise TypeError(
                'The Communication Protocol is only supported on MethodSCRIPT devices.'
            )

        emit_idle_messages: bool

        async with self._lock():
            # this temporarily turns off idle messages to reduce cross-talk
            if emit_idle_messages := await wrap_task(self._comm.GetStatusWhenIdleAsync()):
                await wrap_task(self._comm.SetStatusWhenIdleAsync(False))

            comm = CommProtocolAsync(self.instrument)

            try:
                response = await comm.query(command, delay=delay)
            finally:
                if emit_idle_messages:
                    await wrap_task(self._comm.SetStatusWhenIdleAsync(emit_idle_messages))

        return response

    async def initialize_multiplexer(self, model: AllowedMuxModels) -> int:
        """Initialize the multiplexer.

        Parameters
        ----------
        model : Literal['mux8', 'mux16', 'mux8r2']
            The model of the multiplexer.

            - 'mux8': 8 channels
            - 'mux16': 16 channels
            - 'mux8r2': 8 to 128 channels

        Returns
        -------
        channels : int
            Number of available multiplexes channels. Channel numbers are
            1-based, so they run from 1 to this number.
        """
        mux_model = {
            'mux8': PalmSens.MuxModel.MUX8,
            'mux16': PalmSens.MuxModel.MUX16,
            'mux8r2': PalmSens.MuxModel.MUX8R2,
        }[model]

        async with self._lock():
            if mux_model == PalmSens.MuxModel.MUX8R2 and (
                self._comm.ClientConnection.GetType().Equals(
                    clr.GetClrType(PalmSens.Comm.ClientConnectionPS4)
                )
                or self._comm.ClientConnection.GetType().Equals(
                    clr.GetClrType(PalmSens.Comm.ClientConnectionMS)
                )
            ):
                await wrap_task(self._comm.ClientConnection.ReadMuxInfoAsync())

            self._comm.Capabilities.MuxModel = mux_model

            if self._comm.Capabilities.MuxModel == PalmSens.MuxModel.MUX8:
                self._comm.Capabilities.NumMuxChannels = 8
            elif self._comm.Capabilities.MuxModel == PalmSens.MuxModel.MUX16:
                self._comm.Capabilities.NumMuxChannels = 16
            elif self._comm.Capabilities.MuxModel == PalmSens.MuxModel.MUX8R2:
                await wrap_task(self._comm.ClientConnection.ReadMuxInfoAsync())

        channels = self._comm.Capabilities.NumMuxChannels
        return channels

    async def configure_mux8r2(
        self,
        *,
        connect_se_we: bool = False,
        combine_re_ce: bool = False,
        common_re_ce: bool = False,
        unused_we: Literal['float', 'ground', 'standby'] = 'float',
    ):
        """Configure the Mux8R2 multiplexer.

        This method sets the Mux8R2 parameters globally, including for techniques.
        If you specify [pypalmsens.settings.Multiplexer][] in your technique,
        those settings will override the values set here.

        Parameters
        ---------
        connect_se_we : bool, optional
            Connect the sense electrode to the working electrode. Default is False.
        combine_re_ce : bool, optional
            Combine the reference and counter electrodes. Default is False.
        common_re_ce : bool, optional
            Use channel 1 reference and counter electrodes for all working electrodes. Default is False.
        unused_we : Literal['float', 'ground', 'standby'], optional
            State of the unused channel working electrodes: floating,
            ground, or standby potential. Default is 'float'.
        """
        self.ensure_connection()

        if self._comm.Capabilities.MuxModel != PalmSens.MuxModel.MUX8R2:
            raise ValueError(
                f"Incompatible mux model: {self._comm.Capabilities.MuxModel}, expected 'MUXR2'."
            )

        mux_settings = PalmSens.Method.MuxSettings(False)
        mux_settings.ConnSEWE = connect_se_we
        mux_settings.ConnectCERE = combine_re_ce
        mux_settings.CommonCERE = common_re_ce
        unused_we_setting = {
            'float': PalmSens.Method.MuxSettings.UnselWESetting.FLOAT,
            'ground': PalmSens.Method.MuxSettings.UnselWESetting.GND,
            'standby': PalmSens.Method.MuxSettings.UnselWESetting.VSTDBY,
        }[unused_we]
        mux_settings.UnselWE = unused_we_setting

        async with self._lock():
            await wrap_task(
                self._comm.ClientConnection.SetMuxSettingsAsync(PSComm.MuxType(1), mux_settings)
            )

    async def select_multiplexer_channel(self, channel: int):
        """Select the multiplexer channel.

        Measurements and readings will be routed to this channel.

        If you specify [pypalmsens.settings.Multiplexer][] in your technique,
        those settings override the channel selected here.

        Parameters
        ----------
        channel : int
            Channel number to select, 1-based and matching the numbering on the
            multiplexer. Call `.initialize_multiplexer()` to get the number of
            available channels.
        """
        self.ensure_connection()

        n_channels = self._comm.Capabilities.NumMuxChannels
        if not 1 <= channel <= n_channels:
            raise ValueError(f'Multiplexer channel must be 1-{n_channels}, got {channel}')

        async with self._lock():
            await wrap_task(self._comm.ClientConnection.SetMuxChannelAsync(channel - 1))

    async def disconnect(self):
        """Disconnect from the instrument."""
        if not self.is_connected():
            return

        await wrap_task(self._comm.DisconnectAsync())
        self._comm.Dispose()

        del self._comm
