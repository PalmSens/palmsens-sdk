"""Submodule for managing sessions on a Lablink instance.

Use [Session][] for an authenticated connection to a Lablink
instance. Use [InstrumentClaimBatch][] to group several instrument claims so
they can be released together.

"""

from __future__ import annotations

import asyncio
import logging
from collections.abc import Sequence

import httpx2
import xarray as xr

from ..types import MethodTypeCompatible
from ._client import HttpClient
from ._instrument import Instrument, InstrumentClaim, InstrumentClaimBatch, JsonDict
from ._measurement import Measurement, MeasurementJob
from ._reader import RawDatasetReader, combine_datasets
from .models import LablinkInfo
from .models._method_mapper import to_payload
from .models._public import MeasurementInfo, UserInfo
from .models._wire import (
    EmptyProperty,
    MeasurementListResult,
    MeasurementResult,
    SendWorkflowCommand,
    SimpleInstrumentsCommand,
)

logger = logging.getLogger(__name__)


class Session:
    """
    A session managing a connection to a Lablink instance.

    Use [Session.list_instruments][] to list instruments,
    [Session.claim][] to claim them, and
    [Session.start_measurement][] to run measurements.

    A session belongs to one user account. Lablink has no role-based
    permissions: every registered user can claim instruments, run
    measurements, browse stored data and delete other users' accounts.

    Parameters
    ----------
    base_url : str
        Root URL of the instance, e.g. `"http://192.168.0.123"`.
    token : str
        Token used to authenticate API calls.
    """

    def __init__(
        self,
        base_url: str,
        token: str,
    ):
        self._base_url = httpx2.URL(base_url)
        self._token = token
        self._http = HttpClient(self._base_url.join('/api/v1'), token=token)

        self._info: LablinkInfo | None = None
        self._instruments: list[Instrument] = []
        self._instrument_info: dict[str, JsonDict] = {}

    @property
    def base_url(self) -> str:
        """Base URL of the session instance."""
        return str(self._base_url)

    @property
    def token(self) -> str:
        """Bearer token used to authenticate this session."""
        return self._token

    @property
    def host(self) -> str:
        """Hostname of the session instance."""
        return self._base_url.host

    @property
    def port(self) -> int | None:
        """Port used to reach the session instance."""
        return self._base_url.port

    def __repr__(self) -> str:
        return f'{type(self).__name__}({str(self._base_url)!r})'

    @property
    def info(self) -> LablinkInfo | None:
        """Last fetched metadata, or `None` if not yet fetched.

        Use [get_info][] to (re)populate this.
        """
        return self._info

    async def get_info(self) -> LablinkInfo:
        """Fetch metadata for this instance."""
        data = await self._http.get('/Home/GetInfo')
        self._info = LablinkInfo.from_wire(data.json())
        return self._info

    def get_signalr_url(self) -> str:
        """Return the lablink-wide SignalR hub URL for this instance.

        Re-uses the base_url defined for the session.

        SignalR URLs scoped to events from a specific instrument can be generated using
        [Instrument.get_signalr_url][pypalmsens.lablink.Instrument.get_signalr_url].

        Returns
        -------
        url : str
            Signalr url for this session.
        """
        return str(self._base_url.copy_with(path='/hub'))

    @property
    def instrument_info(self) -> dict[str, dict[str, JsonDict]]:
        """The instrument info from the most recent [get_instrument_info][] call.

        May be stale or empty. Use [list_instruments][] or
        [get_instrument_info][] to update the cache.
        """
        return self._instrument_info

    @property
    def instruments(self) -> list[Instrument]:
        """The instruments from the most recent [list_instruments][] call.

        May be stale or empty. Use [list_instruments][] or
        [get_instrument_info][] update the cache.
        """
        return self._instruments

    async def _get_instruments(self):
        """Helper function to get instrument data and populate caches."""
        data = await self._http.get('/Instruments')
        self._instrument_info = {info['Serial']['Serial']: info for info in data.json()}
        self._instruments = [
            Instrument(serial_number=serial, session=self) for serial in self._instrument_info
        ]

    async def get_instrument_info(self) -> dict[str, JsonDict]:
        """Get info dictionary for currently attached instruments.

        Refreshes the [instrument_info][] dictionary and caches it in-place.

        Returns the result objects from the server's response unchanged.
        The return type is provisional, because the end point has no published schema yet.
        Expect it the return type to change in future versions.

        Returns
        -------
        dict[str, dict[str, Any]]
            A mapping from serial number to instrument info for each currently
            attached instrument.
        """
        await self._get_instruments()
        return self._instrument_info

    async def list_instruments(self) -> list[Instrument]:
        """List currently attached instruments.

        Refreshes the [instruments][] list.

        Returns
        -------
        list of Instrument
            A list of currently attached instruments.
        """
        await self._get_instruments()
        return self._instruments

    def claim(
        self, instruments: Sequence[Instrument], *, auto_release: bool = False
    ) -> InstrumentClaimBatch:
        """Claim multiple instruments in a single server call.

        The claims are held until you release them, or until the enclosing
        `async with` block exits.

        Parameters
        ----------
        instruments : Sequence[Instrument]
            The instruments to claim.
        auto_release : bool, optional
            If True, the server releases the claims after measurement ends.

        Returns
        -------
        claims : InstrumentClaimBatch
            A batch containing the instrument claims.

        Examples
        --------
        As context manager:

        ```python
        async with session.claim(instruments) as claims:
            ...
        ```

        Await directly:

        ```python
        claims = await session.claim(instruments)
        try:
            ...
        finally:
            await claims.release()
        ```
        """
        claims = [
            InstrumentClaim(instrument.serial_number, session=self)
            for instrument in instruments
        ]
        return InstrumentClaimBatch(claims, session=self, auto_release=auto_release)

    async def release(self, instruments: Sequence[InstrumentClaim]) -> None:
        """Release the given instruments back to Lablink.

        Safe to call after the block already released, after the
        server released it, or twice by accident. The instrument becomes
        available to other sessions immediately.

        Parameters
        ----------
        instruments : Sequence[InstrumentClaim]
            Claimed instruments to release.
        """
        props = {instrument.serial_number: EmptyProperty() for instrument in instruments}
        payload = SimpleInstrumentsCommand(
            InstrumentProperties=props, AllInstrumentsMustSucceed=True
        )

        await self._http.post('/Instruments/UnClaim', json=payload.model_dump())

    async def list_measurements(self) -> list[Measurement]:
        """List stored measurements.

        Every measurement run through Lablink is stored on the instance,
        so this also covers measurements started by other users.

        Returns
        -------
        list of Measurement
            A list of measurement references.
        """
        data = await self._http.get('/Measurements')
        refs = [MeasurementListResult.model_validate(item) for item in data.json()]
        return [Measurement(str(ref.Id), session=self) for ref in refs]

    async def _get_measurement_raw_info(self, ref: Measurement | str) -> MeasurementResult:
        if isinstance(ref, Measurement):
            guid = ref.guid
        else:
            guid = ref

        response = await self._http.get(f'/Measurements/{guid}')
        return MeasurementResult.model_validate(response.json())

    async def get_measurement_info(self, ref: Measurement | str) -> MeasurementInfo:
        """Fetch measurement metadata by its reference ID.

        Parameters
        ----------
        ref : Measurement | str
            The measurement to fetch by its string ID.

        Returns
        -------
        MeasurementInfo
            The measurement metadata.
        """
        raw_info = await self._get_measurement_raw_info(ref)
        meas_info = MeasurementInfo.from_dto(raw_info)
        if isinstance(ref, Measurement):
            ref._info = meas_info
        return meas_info

    async def get_measurement(self, ref: Measurement | str) -> Measurement:
        """(Re-)Attach a measurement object to this session.

        Measurement references are bound to the session they came from.
        Re-attach a measurement after a restart, from another
        client, or from a GUID you kept from an earlier run. The metadata is
        fetched and cached on the returned reference.

        Parameters
        ----------
        ref : Measurement | str
            The measurement object or GUID.

        Returns
        -------
        Measurement
            A measurement reference attached to this session.

        Raises
        ------
        LablinkApiError
            No measurement with that GUID.
        """
        info = await self.get_measurement_info(ref)
        measurement = Measurement(info.guid, session=self)
        measurement._info = info
        return measurement

    async def get_measurement_data(self, ref: Measurement | str) -> xr.Dataset | xr.DataTree:
        """Fetch a specific measurement by its reference ID.

        Parameters
        ----------
        ref : Measurement | str
            The measurement to fetch. Can be a Measurement or its string ID.

        Returns
        -------
        xr.Dataset | xr.DataTree
            The parsed measurement data as an xarray object.
        """
        raw_info = await self._get_measurement_raw_info(ref)
        meas_info = MeasurementInfo.from_dto(raw_info)
        root_attrs = meas_info.to_attrs()
        technique_id = root_attrs['measurement.type']

        reader = RawDatasetReader(self._http)
        datasets = await asyncio.gather(*(reader.dataset(raw) for raw in raw_info.RawDataSets))

        if not datasets:
            logger.warning('measurement %r has no RawDataSets', ref)

        return combine_datasets(datasets, root_attrs=root_attrs, technique_id=technique_id)

    async def get_measurements_data(
        self, refs: list[Measurement | str]
    ) -> list[xr.Dataset | xr.DataTree]:
        """Fetch multiple measurements by their reference ID.

        Parameters
        ----------
        refs : list[Measurement | str]
            The measurements to fetch. Each item can be a Measurement or its
            string ID.

        Returns
        -------
        list[xr.Dataset | xr.DataTree]
            The parsed measurement data as xarray objects, in the order of
            `refs`.
        """
        async with asyncio.TaskGroup() as tg:
            tasks = [tg.create_task(self.get_measurement_data(ref)) for ref in refs]
        return [t.result() for t in tasks]

    async def start_measurement(
        self, instruments: Sequence[InstrumentClaim], *, method: MethodTypeCompatible
    ) -> list[MeasurementJob]:
        """Start a measurement on each of the claimed instruments.

        The method is uploaded and the instance takes over execution: the
        measurement keeps running when this client disconnects, and its data is
        stored on the instance when it finishes. Returns immediately.

        Parameters
        ----------
        instruments : Sequence[InstrumentClaim]
            Instruments (claimed) to start measurements on.
        method : MethodTypeCompatible
            The measurement method to apply.

        Returns
        -------
        list[MeasurementJob]
            One job per instrument, each with an associated MeasurementJob.
        """
        payload = {
            **to_payload(method),
            'AllInstrumentsMustSucceed': True,
            'InstrumentProperties': {
                instrument.serial_number: {} for instrument in instruments
            },
        }

        response = await self._http.post('/Instruments/StartMeasurement', json=payload)

        jobs = []
        claims = {claim.serial_number: claim for claim in instruments}

        for data in response.json():
            guid = data['result']
            serial = data['serial']
            claim = claims[serial]
            jobs.append(MeasurementJob(guid=guid, claim=claim))

        return jobs

    async def skip_pre_measurement_stage(self, jobs: Sequence[MeasurementJob]) -> None:
        """Skip the pre-measurement stage on the given measurement jobs.

        Parameters
        ----------
        jobs : Sequence[MeasurementJob]
            The running measurements to skip the pre-stage of.
        """
        payload = {
            'AllInstrumentsMustSucceed': True,
            'InstrumentProperties': {job.serial_number: {} for job in jobs},
        }

        await self._http.post('/Instruments/SkipPreMeasurementStage', json=payload)

    async def pause_measurement(self, jobs: Sequence[MeasurementJob]) -> None:
        """Pause running measurements on the given jobs.

        Parameters
        ----------
        jobs : Sequence[MeasurementJob]
            The measurement jobs to pause.
        """
        payload = {
            'AllInstrumentsMustSucceed': True,
            'InstrumentProperties': {job.serial_number: {} for job in jobs},
        }

        await self._http.post('/Instruments/PauseMeasurement', json=payload)

    async def resume_measurement(self, jobs: Sequence[MeasurementJob]) -> None:
        """Resume a measurement that was previously paused.

        This is the counterpart of [pause_measurement][]. It is not needed after
        a client disconnect: the instance keeps the measurement running and
        resynchronises with a client that reconnects to the same channel.

        Parameters
        ----------
        jobs : Sequence[MeasurementJob]
            The measurement jobs to resume.
        """
        payload = {
            'AllInstrumentsMustSucceed': True,
            'InstrumentProperties': {job.serial_number: {} for job in jobs},
        }

        await self._http.post('/Instruments/ResumeMeasurement', json=payload)

    async def abort_measurement(self, jobs: Sequence[MeasurementJob]) -> None:
        """Abort a running measurement and cancel job.

        Parameters
        ----------
        jobs : Sequence[MeasurementJob]
            The measurement to abort.
        """
        payload = {
            'AllInstrumentsMustSucceed': True,
            'InstrumentProperties': {job.serial_number: {} for job in jobs},
        }

        await self._http.post('/Instruments/AbortMeasurement', json=payload)

    async def start_workflow(
        self, instruments: Sequence[InstrumentClaim], *, workflow: str
    ) -> None:
        """Start a workflow on the given instruments.

        Parameters
        ----------
        instruments : Sequence[InstrumentClaim]
            The claimed instruments that will run the workflow.
        workflow : str
            Name of the workflow to start.
        """
        data = {
            'AllInstrumentsMustSucceed': True,
            'InstrumentProperties': {
                instrument.serial_number: workflow for instrument in instruments
            },
        }
        payload = SendWorkflowCommand.model_validate(data).model_dump()
        await self._http.post('/Instruments/SendWorkflow', json=payload)

    async def list_users(self) -> list[UserInfo]:
        """Get list of users.

        Returns
        -------
        users : list[UserInfo]
            List of user info
        """
        data = await self._http.get('/Users')
        return [UserInfo.from_wire(item) for item in data.json()]

    async def delete_user(self, user: UserInfo | str) -> None:
        """Delete a user by their identifier.

        Users are deleted using their unique identifier (GUID),
        either using the `guid` attribute from the `UserInfo` instance or
        directly as a string.

        Parameters
        ----------
        user: UserInfo | str
            The identifier for the user to delete. This can be either an instance
            of UserInfo, or a GUID string.
        """
        if isinstance(user, UserInfo):
            guid = user.guid
        else:
            guid = user

        await self._http.delete(f'/Users/{guid}')

    async def delete_measurements(self, measurements: list[Measurement | str]) -> None:
        """Delete measurement data from Lablink.

        Measurements are deleted by their unique identifier (GUID),
        either using the `guid` attribute from the `Measurement` instance or
        directly as a string.

        Parameters
        ----------
        measurements : list[Measurement | str]
            A list of measurements to delete. Each item in the list can be
            either an instance of `Measurement` or a GUID string.
        """
        payload = [
            item.guid if isinstance(item, Measurement) else item for item in measurements
        ]

        await self._http.delete('/Measurements/BatchDelete', json=payload)
