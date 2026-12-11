"""Submodule for measurement references and jobs.

[Measurement][] references a stored or running measurement, [MeasurementJob][]
tracks a measurement in progress, and [MeasurementJobBatch][] groups the jobs
started in one call.
"""

from __future__ import annotations

import asyncio
import random
from collections.abc import Iterator, Sequence
from typing import TYPE_CHECKING, Any, ClassVar

import xarray as xr

from ._errors import NoActiveMeasurementError
from .models._public import MeasurementInfo

if TYPE_CHECKING:
    from ._instrument import InstrumentClaim, InstrumentClaimBatch
    from ._session import Session


class Measurement:
    """
    A reference to a measurement.

    Holds the GUID of a stored measurement and an optional session link. Every
    measurement run through Lablink is stored on the instance, so the GUID stays
    valid after the measurement finishes. Fetch metadata with [get_info][] and
    the data with [get_data][]. Turn a stored GUID back into a live reference
    with [Session.get_measurement][pypalmsens.lablink.Session.get_measurement].
    """

    __slots__: ClassVar[tuple[str, ...]] = ('_guid', '_info', '_session')

    def __init__(self, guid: str, *, session: Session | None = None):
        self._guid: str = guid
        self._session: Session | None = session
        self._info: MeasurementInfo | None = None

    def __repr__(self) -> str:
        return f'{type(self).__name__}(guid={self.guid!r})'

    @property
    def guid(self) -> str:
        """
        The unique identifier of the measurement.

        Returns
        -------
        str
            Measurement GUID.
        """
        return self._guid

    @property
    def info(self) -> MeasurementInfo | None:
        """Last fetched metadata, or `None` if not yet fetched.

        May be stale or empty.

        See [get_info][] to (re)populate this.
        """
        return self._info

    async def get_info(self) -> MeasurementInfo:
        """
        Fetch measurement metadata from the session.

        Returns
        -------
        MeasurementInfo
            Measurement metadata including method name, instrument, and method used.

        Raises
        ------
        ConnectionError
            If this reference is detached from a session. Re-attach it with
            `await session.get_measurement(guid)`.
        """
        if self._session is None:
            raise ConnectionError(
                f'This {type(self).__name__} is detached. Reattach it with '
                'await session.get_measurement(guid) before fetching metadata.'
            )

        info = await self._session.get_measurement_info(self.guid)
        self._info = info
        return info

    async def get_data(self) -> xr.Dataset | xr.DataTree:
        """
        Retrieve recorded data for this measurement.

        Returns
        -------
        xarray.Dataset or xarray.DataTree
            Measurement data. A `Dataset` is returned for a single
            measurement, a `DataTree` when the measurement contains
            repeated/stacked runs.

        Raises
        ------
        ConnectionError
            If this reference is detached from a session. Re-attach it with
            `await session.get_measurement(guid)`.
        """
        if self._session is None:
            raise ConnectionError(
                f'This {type(self).__name__} is detached. Reattach it with '
                'await session.get_measurement(guid) before fetching data.'
            )
        return await self._session.get_measurement_data(self)

    async def delete(self) -> None:
        """
        Delete this measurement from the server.

        Raises
        ------
        ConnectionError
            If this reference is detached from a session. Re-attach it with
            `await session.get_measurement(guid)`.
        """
        if self._session is None:
            raise ConnectionError(
                f'This {type(self).__name__} is detached. Reattach it with '
                'await session.get_measurement(guid) before deleting.'
            )
        return await self._session._http.delete(f'/Measurements/{self.guid}/Delete')


class MeasurementJob:
    """
    A job representing an ongoing measurement.

    Holds the GUID of a measurement in progress and its instrument claim. The
    measurement runs on the instance, independent of this client: it keeps going
    if your session ends. Await the job to wait for it and get a
    [Measurement][] reference. The claim stays yours until you release it.
    """

    def __init__(self, guid: str, *, claim: InstrumentClaim) -> None:
        self._guid: str = guid
        self._claim: InstrumentClaim = claim
        self._is_finished: bool = False

    def __repr__(self) -> str:
        return (
            f'{type(self).__name__}(guid={self.guid!r}, serial_number={self.serial_number!r})'
        )

    @property
    def guid(self) -> str:
        """
        The unique identifier of the measurement being performed.

        Returns
        -------
        str
            Measurement GUID.
        """
        return self._guid

    @property
    def claim(self) -> InstrumentClaim:
        """The instrument claim associated with the measurement job."""
        return self._claim

    @property
    def serial_number(self) -> str:
        """Serial number of the instrument carrying out the measurement."""
        return self._claim.serial_number

    @property
    def is_finished(self) -> bool:
        """True if the measurement has finished."""
        return self._is_finished

    async def result(
        self,
        *,
        initial: float = 1.0,
        cap: float = 30.0,
        factor: float = 2.0,
        jitter: float = 0.15,
        timeout: float | None = None,
    ) -> Measurement:
        """
        Wait for the measurement to finish and return a reference.

        Polls `claim.get_active_measurement()` with exponential backoff so
        short jobs are caught quickly while long ones stay cheap.

        Parameters
        ----------
        initial : float, optional
            Delay before the first retry, in seconds. Defaults to 1.0.
        cap : float, optional
            Maximum delay between polls, in seconds. Defaults to 30.0.
        factor : float, optional
            Multiplier applied to the delay after each poll. Defaults to 2.0.
        jitter : float, optional
            Fractional randomness added to each delay (e.g., 0.15 for +/-15%).
            Defaults to 0.15.
        timeout : float or None, optional
            Total seconds to wait before giving up; None waits indefinitely.
            Defaults to None.

        Returns
        -------
        Measurement
            A reference to the finished measurement.

        Raises
        ------
        TimeoutError
            If `timeout` is set and the measurement does not finish in time.
        """
        loop = asyncio.get_running_loop()
        deadline = loop.time() + timeout if timeout else None
        delay = initial

        while True:
            await asyncio.sleep(delay * (1 + random.uniform(-jitter, jitter)))
            delay = min(delay * factor, cap)

            try:
                active = await self._claim.get_active_measurement()
            except NoActiveMeasurementError:
                break

            if not active or active.guid != self.guid:
                break

            if deadline and loop.time() >= deadline:
                raise TimeoutError(f'measurement {self.guid} did not finish in {timeout}s')

        self._is_finished = True

        return Measurement(self.guid, session=self._claim._session)

    def __await__(self):
        return self.result().__await__()

    async def abort(self) -> None:
        """Abort the measurement."""
        return await self._claim.abort_measurement()

    async def pause(self) -> None:
        """Pause the measurement."""
        return await self._claim.pause_measurement()

    async def resume(self) -> None:
        """Resume the measurement."""
        return await self._claim.resume_measurement()


class MeasurementJobBatch(Sequence[MeasurementJob]):
    """Jobs started by one `start_measurement` call.

    Iterate over the individual jobs, or await to wait for all of them:

        batch = await claims.start_measurement(method=method)
        measurements = await batch

    Waiting is per job: the result list holds a [Measurement][] for each job
    that finished, or the exception that job raised. The start itself is
    all-or-nothing, so a failed start raises and never yields a batch.
    """

    __slots__: ClassVar[tuple[str, ...]] = ('_claims', '_jobs')

    def __init__(
        self,
        jobs: Sequence[MeasurementJob],
        *,
        claims: InstrumentClaimBatch,
    ) -> None:
        self._jobs: tuple[MeasurementJob, ...] = tuple(jobs)
        self._claims: InstrumentClaimBatch = claims

    def __len__(self) -> int:
        return len(self._jobs)

    def __getitem__(self, index):
        return self._jobs[index]

    def __iter__(self) -> Iterator[MeasurementJob]:
        return iter(self._jobs)

    @property
    def claims(self) -> InstrumentClaimBatch:
        """The instrument claims associated with the jobs."""
        return self._claims

    @property
    def guids(self) -> tuple[str, ...]:
        """The unique identifiers of the measurement being performed."""
        return tuple(job.guid for job in self._jobs)

    @property
    def serial_numbers(self) -> tuple[str, ...]:
        """Serial numbers of the instruments carrying out the measurement."""
        return tuple(job.serial_number for job in self._jobs)

    @property
    def is_finished(self) -> bool:
        """True if all measurements have finished."""
        return all(job.is_finished for job in self._jobs)

    def wait(self, **options: Any) -> asyncio.Task[list[BaseException | Measurement]]:
        """Wait for all measurements in this batch to finish.

        Options are passed to [MeasurementJob.result][].

        Returns
        -------
        asyncio.Task[list[BaseException | Measurement]]
            Await it for one entry per job: a [Measurement][] reference, or the
            exception that job raised. Jobs are waited on independently, so one
            failing job does not cancel the others.
        """
        return asyncio.ensure_future(self._collect(options))

    async def _collect(self, options: dict[str, Any]) -> list[BaseException | Measurement]:
        results = await asyncio.gather(
            *(job.result(**options) for job in self._jobs),
            return_exceptions=True,
        )
        return results

    def __await__(self):
        return self.wait().__await__()

    async def abort(self) -> None:
        """Abort the measurements."""
        await self._claims._session.abort_measurement(self._jobs)

    async def pause(self) -> None:
        """Pause the measurements."""
        await self._claims._session.pause_measurement(self._jobs)

    async def resume(self) -> None:
        """Resume the measurements."""
        await self._claims._session.resume_measurement(self._jobs)
