"""Submodule for instrument references and claims.

[Instrument][] holds an instrument's metadata and status. Use
[InstrumentClaim][] as an async context manager for a claimed
instrument. The claim is released when the context exits.

"""

from __future__ import annotations

import asyncio
from collections.abc import Sequence
from typing import (
    TYPE_CHECKING,
    Any,
    ClassVar,
    Literal,
    Protocol,
    Self,
    overload,
    runtime_checkable,
)

from typing_extensions import override

from pypalmsens.lablink._measurement import MeasurementJobBatch
from pypalmsens.lablink.models._wire import EmptyProperty, SimpleInstrumentsCommand

from .._converters import cr_string_to_sig_exp, pr_string_to_sig_exp
from .._types import (
    AllowedCurrentRanges,
    AllowedPotentialRanges,
    MethodTypeCompatible,
)
from ..exceptions import MethodIncompatibleError
from ._measurement import Measurement, MeasurementJob
from .models._method_mapper import to_payload
from .models._wire import (
    BiPotMode,
    CellMode,
    CellState,
    ConfigureInstrumentsProperties,
    MainsFrequency,
    MeasuringRange,
    MultiChannelRole,
    SignalTrain,
    Volt,
)

if TYPE_CHECKING:
    from ._session import Session


JsonDict = dict[str, Any]


@runtime_checkable
class Releasable(Protocol):
    async def release(self) -> None: ...

    @property
    def serial_number(self) -> str: ...


class InstrumentReadsMixin:
    _serial: str
    _session: Session

    @property
    def info(self) -> JsonDict:
        """The instrument info from the most recent [get_info][] call.

        May be stale or empty.
        """
        return self._session.instrument_info[self._serial]

    def require_supports(self, method: MethodTypeCompatible) -> None:
        model = self.info['Model']
        errors = method.capability_errors(model)

        if errors:
            raise MethodIncompatibleError(method=method, model=model, errors=errors)

    async def get_info(self) -> JsonDict:
        """Get info for instrument as a raw JSON object.

        Returns the result object from the server's response unchanged.
        The return type is provisional, because the end point has no published schema yet.
        Expect it the return type to change in future versions.

        Returns
        -------
        info : JsonDict
            The decoded JSON response as a plain `dict`.
        """
        info = await self._session.get_instrument_info()
        return info[self._serial]

    def get_signalr_url(self) -> str:
        """Return the signalr URL for this instrument.

        Re-uses the `base_url` defined for the session.

        Returns
        -------
        url : str
            Signalr url scoped to this instrument.
        """
        url = self._session._base_url.copy_with(
            path='/hub', params={'instrumentId': self._serial}
        )
        return str(url)

    async def get_configuration(self) -> JsonDict:
        """Get the current configuration for this instrument as a raw JSON object.

        Returns the result object from the server's response unchanged.
        The return type is provisional, because the end point has no published schema yet.
        Expect it the return type to change in future versions.

        Returns
        -------
        JsonDict
            The decoded JSON response as a plain `dict`.
        """
        response = await self._session._http.get(f'/Instrument/{self._serial}/Configuration')
        data = response.json()
        return data['result']

    async def get_capabilities(self) -> JsonDict:
        """Fetch the capabilities of this instrument as a raw JSON object.

        Returns the result object from the server's response unchanged.
        The return type is provisional, because the end point has no published schema yet.
        Expect it the return type to change in future versions.

        Returns
        -------
        JsonDict
            The decoded JSON response as a plain `dict`.
        """
        response = await self._session._http.get(f'/Instrument/{self._serial}/Capabilities')
        data = response.json()
        return data['result']

    async def get_active_measurement(self) -> Measurement:
        """Return the active measurement, if any.

        Returns
        -------
        measurement : Measurement
            Reference to the active measurement

        Raises
        ------
        NoActiveMeasurementError
            If there is no active measurement.
        """
        response = await self._session._http.get(
            f'/Instrument/{self._serial}/CurrentMeasurement'
        )
        data = response.json()
        guid = data['result']['id']
        return Measurement(guid=guid, session=self._session)

    async def get_state(self) -> JsonDict:
        """Fetch the current state of this instrument as a raw JSON object.

        Returns the result object from the server's response unchanged.
        The return type is provisional, because the end point has no published schema yet.
        Expect it the return type to change in future versions.

        Returns
        -------
        JsonDict
            The decoded JSON response as a plain `dict`.
        """
        response = await self._session._http.get(f'/Instrument/{self._serial}/State')
        data = response.json()
        return data['result']


class Instrument(InstrumentReadsMixin):
    """
    A reference to an instrument or channel.

    Instruments can be connected via USB to a Lablink Hub, or internally
    in a multi-channel device (Rackmount).

    Instruments or channels are identified by serial number
    and show up on the instance as soon as they are plugged in.
    Control requires a [claim][].
    """

    __slots__: ClassVar[tuple[str, ...]] = ('_serial', '_session')

    def __init__(self, serial_number: str, session: Session):
        self._serial: str = serial_number
        self._session: Session = session

    def __repr__(self) -> str:
        return f'{type(self).__name__}(serial_number={self.serial_number!r})'

    def __eq__(self, other: object) -> bool:  # value semantics: serial only
        return isinstance(other, Instrument) and self._serial == other._serial

    def __hash__(self) -> int:
        return hash(self._serial)

    @property
    def serial_number(self) -> str:
        """The serial number of the instrument."""
        return self._serial

    def claim(self, *, auto_release: bool = False) -> InstrumentClaim:
        """Claim this instrument.

        The claim is held until you release it, or until the enclosing
        `async with` block exits.

        Parameters
        ----------
        auto_release: bool, optional
            If True, the server releases the claim after measurement ends.

        Returns
        -------
        claim : InstrumentClaim
            Claimed instrument

        Examples
        --------
        As context manager:

        ```python
        async with instrument.claim() as claim:
            ...
        ```

        Await directly:

        ```python
        claim = await instrument.claim()
        try:
            ...
        finally:
            await claim.release()
        ```
        """
        return InstrumentClaim(self._serial, session=self._session, auto_release=auto_release)


class InstrumentClaim(InstrumentReadsMixin):
    """
    Claim an instrument.

    There are two ways to acquire a claim:

        # via context manager
        async with instrument.claim() as claim:
            ...

        # or await directly
        claim = await instrument.claim()
        try:
            ...
        finally:
            await claim.release()

    Prefer `async with`. The claim is released even if the body raises, and
    before the exception leaves your code. If you await directly, you're
    responsible for releasing the claim by calling [release][].

    While you hold a claim the instrument is shown as claimed to other users,
    and it stays claimed across disconnects. A claim is a courtesy, not a
    lock: any user can release any claim from the Lablink dashboard.

    If you lose track of a claim, release it from the Lablink dashboard or
    through [Session.release][pypalmsens.lablink.Session.release].
    """

    __slots__: ClassVar[tuple[str, ...]] = (
        '_auto_release',
        '_serial',
        '_session',
    )

    def __init__(self, serial: str, *, session: Session, auto_release: bool = False):
        self._serial: str = serial
        self._session: Session = session
        self._auto_release: bool = auto_release

    def __repr__(self) -> str:
        return f'{type(self).__name__}(serial_number={self.serial_number!r})'

    def __eq__(self, other: object) -> bool:  # value semantics: serial only
        return isinstance(other, InstrumentClaim) and self._serial == other._serial

    def __hash__(self) -> int:
        return hash(self._serial)

    def _acquire(self) -> asyncio.Task[Self]:
        method = 'Claim' if self._auto_release else 'ManualClaim'
        return asyncio.ensure_future(
            self._session._http.post(f'/Instrument/{self._serial}/{method}')
        )

    def __await__(self):
        yield from self._acquire().__await__()
        return self

    async def __aenter__(self) -> Self:
        await self._acquire()
        return self

    async def __aexit__(self, *exc) -> None:
        await self.release()

    @property
    def serial_number(self) -> str:
        """The serial number of the claimed instrument."""
        return self._serial

    async def release(self) -> None:
        """Release the instrument claim.

        Safe to call after the block already released, after the
        server released it, or twice by accident. The instrument becomes
        available to other sessions immediately.
        """
        await self._session._http.post(f'/Instrument/{self._serial}/Unclaim')

    async def set_cell_mode(self, mode: Literal['potentiostatic', 'galvanostatic']) -> None:
        """Set active measurement mode of the instrument.

        Parameters
        ----------
        mode : str
            One of 'potentiostatic' or 'galvanostatic'.
        """
        payload = CellMode[mode.capitalize()].value
        await self._session._http.post(f'/Instrument/{self._serial}/SetCellMode', json=payload)

    async def set_cell_state(self, state: Literal['off', 'on']) -> None:
        """Sets the cell state.

        Parameters
        ----------
        state : str
            Set the cell 'on' or 'off'
        """
        payload = CellState[state.capitalize()].value
        await self._session._http.post(f'/Instrument/{self._serial}/SetCellState', json=payload)

    async def start_measurement(self, method: MethodTypeCompatible) -> MeasurementJob:
        """Start a measurement on this instrument.

        Returns immediately: the instance takes over execution, so the
        measurement continues even if this client disconnects. Await the
        returned job to wait for the measurement.

        Parameters
        ----------
        method : MethodTypeCompatible
            The measurement technique and parameters to run.

        Returns
        -------
        job : MeasurementJob
            Reference to the measurement job
        """
        self.require_supports(method)

        payload = to_payload(method)

        response = await self._session._http.post(
            f'/Instrument/{self._serial}/StartMeasurement', json=payload
        )

        data = response.json()

        return MeasurementJob(guid=data['result'], claim=self)

    async def skip_pre_measurement_stage(self) -> None:
        """Skip the initial pre-measurement setup step.

        Useful when you want to begin measuring without running
        through all calibration steps.
        """
        await self._session._http.post(f'/Instrument/{self._serial}/SkipPreMeasurementStage')

    async def pause_measurement(self) -> None:
        """Pause a running measurement.

        The instrument holds its current state and resumes later.
        """
        await self._session._http.post(f'/Instrument/{self._serial}/PauseMeasurement')

    async def resume_measurement(self) -> None:
        """Resume a previously paused measurement."""
        await self._session._http.post(f'/Instrument/{self._serial}/ResumeMeasurement')

    async def abort_measurement(self) -> None:
        """Stop and release a running measurement.

        The instrument resets to the pre-measurement state after aborting.
        """
        await self._session._http.post(f'/Instrument/{self._serial}/AbortMeasurement')

    async def _set_custom_name(self, name: str) -> None:
        """Set a custom display name for the instrument.

        Parameters
        ----------
        name : str
            Custom name to assign to the instrument
        """
        await self._session._http.post(f'/Instrument/{self._serial}/SetCustomName', json=name)

    async def configure(
        self,
        mains_frequency: Literal['auto', 50, 60] | None = None,
        signal_train: Literal['lowspeed', 'highspeed', 'maximumrange'] | None = None,
        multichannel_role: Literal['standalone', 'main', 'follower'] | None = None,
    ) -> None:
        """Configure this instrument.

        Parameters
        ----------
        mains_frequency : int or None, optional
            Set the DC mains frequency in to 50 or 60 Hz, depending on your region.
            Use 'auto' for automatic determination of the mains frequency.

            The mains frequency of the power grid couples into the measured current.
            The instrument filters sampling at that frequency.
        signal_train : str or None, optional
            Speed of the analog input train (e.g. 'lowspeed', 'highspeed').
        multichannel_role : str or None, optional
            Role for multi-channel mode ('standalone', 'main', 'follower').
        """
        _MainsFrequency = (
            {
                50: MainsFrequency.Hz50,
                60: MainsFrequency.Hz60,
                'auto': MainsFrequency.Undefined,
            }[mains_frequency]
            if mains_frequency
            else None
        )

        _SignalTrain = (
            {
                'lowspeed': SignalTrain.LowSpeed,
                'highspeed': SignalTrain.HighSpeed,
                'maximumrange': SignalTrain.MaximumRange,
            }[signal_train]
            if signal_train
            else None
        )

        _MultiChannelRole = (
            {
                'standalone': MultiChannelRole.Standalone,
                'main': MultiChannelRole.Master,
                'follower': MultiChannelRole.Slave,
            }[multichannel_role]
            if multichannel_role
            else None
        )

        config = ConfigureInstrumentsProperties(
            MainsFrequency=_MainsFrequency,
            SignalTrain=_SignalTrain,
            MultiChannelRole=_MultiChannelRole,
            HardwareSyncAllowed=False,  # deprecated on the lablink api side
        )

        # TODO: How does the endpoint handle null?
        # If the endpoint treats this as a patch,
        # nulls may clear settings or be rejected
        # by_alias: the python field names are MainsFrequency_1 & co, which the hub ignores.
        # mode='json': otherwise the dump carries enum members, which json= cannot encode.
        payload = config.model_dump(exclude_none=True, by_alias=True, mode='json')

        await self._session._http.post(
            f'/Instrument/{self._serial}/ConfigureInstrument', json=payload
        )

    async def start_workflow(self, workflow: str) -> None:
        """Start a workflow on the instrument.

        Parameters
        ----------
        workflow : str
            Name of the workfrow to execute on the instrument.
        """
        await self._session._http.post(
            f'/Instrument/{self._serial}/SendWorkflow', json=workflow
        )

    async def set_current_range(self, current_range: AllowedCurrentRanges) -> None:
        """Set the current measurement range.

        Parameters
        ----------
        current_range : AllowedCurrentRanges
            The desired range as a string (e.g. '1 mA').
        """
        # TODO: investigate intention behind MeasuringRange
        sig, exp = cr_string_to_sig_exp(current_range)
        config = MeasuringRange(Significant=sig, Exponent=exp)
        payload = config.model_dump()
        await self._session._http.post(
            f'/Instrument/{self._serial}/SetCurrentRange',
            json=payload,
        )

    async def set_potential_range(self, potential_range: AllowedPotentialRanges) -> None:
        """Set the potential measurement range.

        Parameters
        ----------
        potential_range : AllowedPotentialRanges
            The desired range as a string (e.g. '100 mV').
        """
        # TODO: investigate intention behind MeasuringRange
        sig, exp = pr_string_to_sig_exp(potential_range)
        config = MeasuringRange(Significant=sig, Exponent=exp)
        payload = config.model_dump()
        await self._session._http.post(
            f'/Instrument/{self._serial}/SetPotentialRange', json=payload
        )

    async def set_current(self, current: float) -> None:
        """Set the cell current (galvanostatic mode).

        Parameters
        ----------
        current : float
            Current value in µA.
        """
        await self._session._http.post(
            f'/Instrument/{self._serial}/SetCurrent',
            json=current,
        )

    async def set_potential(self, potential: float) -> None:
        """Set the working electrode (WE) potential relative to the reference
        electrode (RE).

        Parameters
        ----------
        potential : float
            WE potential in volts.
        """
        await self._session._http.post(
            f'/Instrument/{self._serial}/SetPotential',
            json=potential,
        )

    async def set_bipot_enabled(self, state: bool) -> None:
        """Enable or disable the second working electrode (bipot, WE2).

        Parameters
        ----------
        state : bool
            True = bipotentiostat on (WE2 active), False = off.
        """
        await self._session._http.post(f'/Instrument/{self._serial}/SetBiPotState', json=state)

    async def set_bipot_current_range(self, current_range: AllowedCurrentRanges) -> None:
        """Set the current range of the second working electrode (bipot, WE2).

        Parameters
        ----------
        current_range : AllowedCurrentRanges
            Desired WE2 current range as a string (e.g. '1 mA').
        """
        # TODO: investigate intention behind MeasuringRange
        sig, exp = cr_string_to_sig_exp(current_range)
        config = MeasuringRange(Significant=sig, Exponent=exp)
        payload = config.model_dump()

        await self._session._http.post(
            f'/Instrument/{self._serial}/SetBiPotCurrentRange',
            json=payload,
        )

    async def set_bipot_mode(self, mode: Literal['constant', 'offset']) -> None:
        """Set how the second working electrode (WE2) is coupled to WE1.

        - `constant`: WE2 is held at a fixed potential vs. the RE while
          WE1 is stepped or swept independently.
        - `offset`: WE2 tracks WE1, maintained at a fixed potential
          difference from WE1 as WE1 changes.

        Parameters
        ----------
        mode : str
            Coupling mode: 'constant' or 'offset'.
        """
        payload = BiPotMode[mode.capitalize()].value

        await self._session._http.post(f'/Instrument/{self._serial}/SetBiPotMode', json=payload)

    async def set_bipot_potential(self, potential: float) -> None:
        """Set the potential of the second working electrode (WE2).

        Parameters
        ----------
        potential : float
            WE2 setpoint in volts. Absolute vs. RE in constant mode, or the
            WE1-relative offset in offset mode.
        """
        config = Volt(Value=potential)
        payload = config.model_dump()

        await self._session._http.post(
            f'/Instrument/{self._serial}/SetBiPotPotential',
            json=payload,
        )


class InstrumentClaimBatch(Sequence[InstrumentClaim]):
    """
    Claim a batch of instruments.

    There are two ways to acquire a claim:

        # via context manager
        async with session.claim(instrument) as claims:
            ...

        # or await directly
        claims = await session.claim(instruments)
        try:
            ...
        finally:
            await claims.release()

    Prefer `async with`. The claim is released even if the body raises, and
    before the exception leaves your code. If you await directly, you're
    responsible for releasing the claim by calling [release][].

    If you lose track of a claim, release it from the Lablink dashboard or
    through [Session.release][pypalmsens.lablink.Session.release].

    Parameters
    ----------
    claims : list of InstrumentClaim
        The list of instrument claims to manage.
    """

    def __init__(
        self,
        claims: list[InstrumentClaim],
        *,
        session: Session,
        auto_release: bool = False,
    ):
        self.claims: list[InstrumentClaim] = claims
        self._session: Session = session
        self._auto_release = auto_release

    @override
    def __repr__(self):
        return f'{type(self).__name__}({self.claims})'

    @overload
    def __getitem__(self, index: int) -> InstrumentClaim: ...

    @overload
    def __getitem__(self, index: slice) -> list[InstrumentClaim]: ...

    @override
    def __getitem__(self, index) -> InstrumentClaim | list[InstrumentClaim]:
        return self.claims[index]

    @override
    def __len__(self):
        return len(self.claims)

    def _acquire(self) -> asyncio.Task[Self]:
        method = 'Claim' if self._auto_release else 'ManualClaim'

        props = {instrument.serial_number: EmptyProperty() for instrument in self}
        payload = SimpleInstrumentsCommand(
            InstrumentProperties=props, AllInstrumentsMustSucceed=True
        )
        return asyncio.ensure_future(
            self._session._http.post(f'/Instruments/{method}', json=payload.model_dump())
        )

    def __await__(self):
        yield from self._acquire().__await__()
        return self

    async def __aenter__(self) -> Self:
        await self._acquire()
        return self

    async def __aexit__(self, *exc) -> None:
        await self.release()

    async def release(self) -> None:
        """Release all instrument claims in this batch.

        Safe to call after the block already released, after the
        server released it, or twice by accident. The instrument becomes
        available to other sessions immediately.
        """
        tasks = [claim.release() for claim in self.claims]
        _ = await asyncio.gather(*tasks)

    async def start_measurement(self, method: MethodTypeCompatible) -> MeasurementJobBatch:
        """Start a measurement on all instruments.

        Parameters
        ----------
        method : MethodTypeCompatible
            The measurement technique and parameters to run.

        Returns
        -------
        jobs: MeasurementJobBatch
            Reference to the batch measurement job
        """
        jobs = await self._session.start_measurement(self.claims, method=method)
        return MeasurementJobBatch(jobs, claims=self)
