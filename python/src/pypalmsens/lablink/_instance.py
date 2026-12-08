"""Submodule for discovering and connecting to Lablink instances.

Use [discover][pypalmsens.lablink.discover] to find Lablink instances on the network.
[Instance][] is a discovered instance with basic metadata. Use
[login][] to start an authenticated session.
"""

from __future__ import annotations

import warnings

import httpx2

from ._client import HttpClient
from ._session import Session
from ._version import SUPPORTED
from .models import LablinkInfo
from .models._wire import AuthRequestModel, AuthResponseModel


class Instance:
    """
    A reference to a Lablink instance.

    Exposes basic metadata through properties and provides
    [get_info][] to refresh that information. Use [login][] for
    an authenticated session.

    Parameters
    ----------
    base_url : str
        Root URL of the instance, e.g. `"http://192.168.0.123"`.
    """

    def __init__(self, base_url: str):
        self._base_url = httpx2.URL(base_url)
        self._http = HttpClient(self._base_url.join('/api/v1'))
        self._info: LablinkInfo | None = None

    @property
    def base_url(self) -> str:
        """Base URL of the instance."""
        return str(self._base_url)

    @property
    def host(self) -> str:
        """Hostname of the instance."""
        return self._base_url.host

    @property
    def port(self) -> int | None:
        """Port used to reach the instance."""
        return self._base_url.port

    def __repr__(self) -> str:
        return f'{type(self).__name__}({str(self._base_url)!r})'

    @property
    def info(self) -> LablinkInfo | None:
        """Last fetched metadata, or `None` if not yet fetched.

        May be stale or empty.

        See [get_info][] to (re)populate this.
        """
        return self._info

    async def get_info(self) -> LablinkInfo:
        """
        Fetch instance metadata from the lablink server.

        Returns
        -------
        LablinkInfo
            Instance metadata including name, version and serial number.
        """
        data = await self._http.get('/Home/GetInfo')
        self._info = LablinkInfo.from_wire(data.json())
        if not self._info.is_supported:
            msg = (
                f'LabLink instance at {self.base_url} reports version {self._info.version}. '
                f'This version of pypalmsens supports {SUPPORTED}. '
                'Calls may fail or behave unexpectedly. '
                'Upgrade pypalmsens or the LabLink server.'
            )
            warnings.warn(msg, stacklevel=2)

        return self._info

    async def register_new_user(self, name: str, password: str) -> None:
        """
        Register a new user account.

        Parameters
        ----------
        name : str
            The username for authentication.
        password : str
            The password for authentication.
        """
        payload = AuthRequestModel(UserName=name, Password=password).model_dump()

        await self._http.post('/Auth/Register', json=payload)

    async def login(self, name: str, password: str) -> Session:
        """Start an authenticated session with this lablink instance.

        Parameters
        ----------
        name : str
            The username for authentication.
        password : str
            The password for authentication.

        Returns
        -------
        Session
            A new session object for this instance.
        """
        payload = AuthRequestModel(UserName=name, Password=password).model_dump()

        data = await self._http.post('/Auth/ApiKey', json=payload)
        auth = AuthResponseModel.model_validate(data.json())
        assert auth.Token
        return Session(base_url=self.base_url, token=auth.Token)
