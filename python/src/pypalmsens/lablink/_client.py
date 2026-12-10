from __future__ import annotations

import ssl
from importlib.resources import files
from json import JSONDecodeError
from typing import Any

import httpx2

from ._errors import LablinkApiError, build_error, classify

LABLINK_ROOT_CERT = files('pypalmsens.lablink.certs') / 'lablink-root-ca.pem'

MULTI_STATUS = 207
"""Batch answers: one result per instrument."""


def _api_error(response: httpx2.Response, message: str) -> LablinkApiError:
    """Error for a body without an `exceptionMessage`."""
    return classify(response.status_code)(
        message,
        status_code=response.status_code,
        response=response,
    )


def _body_message(data: object, response: httpx2.Response) -> str:
    """The most useful text a body without an `exceptionMessage` offers."""
    if isinstance(data, dict):
        names = ('title', 'detail', 'Message', 'message')
        parts = [str(data[name]) for name in names if data.get(name)]

        errors = data.get('errors')
        if isinstance(errors, dict):
            parts += [f'{field}: {", ".join(map(str, msgs))}' for field, msgs in errors.items()]
        else:
            # Validation answers map a field name to a list of messages.
            parts += [
                f'{field}: {msg}'
                for field, msgs in data.items()
                if isinstance(msgs, list)
                for msg in msgs
            ]

        if parts:
            return '\n'.join(parts)

    return response.reason_phrase


class HttpClient:
    """Async wrapper around the Lablink REST API.

    Use it inside the event loop that runs its requests.
    """

    SNI: str = 'lablink.local'

    def __init__(self, api_base: str | httpx2.URL, token: str | None = None):
        self.last_response: httpx2.Response | None = None
        self.base_url: httpx2.URL = httpx2.URL(api_base)

        # Server uses PalmSens' internal lablink CA (bundled, public)
        # and its certs only cover 'lablink.local', no IPs which is
        # what we connect to. So: verify against the lablink root,
        # dial the IP, but present 'lablink.local' as the TLS name.
        # VERIFY_X509_STRICT is off because the lablink root CA lacks keyUsage
        # (rejected by Python 3.13+ strict mode).
        ctx = ssl.create_default_context(cafile=str(LABLINK_ROOT_CERT))
        ctx.verify_flags &= ~ssl.VERIFY_X509_STRICT

        self._client: httpx2.AsyncClient = httpx2.AsyncClient(
            base_url=self.base_url, timeout=10.0, verify=ctx
        )
        self._client.headers['Host'] = 'lablink.local'

        self._token: str | None = None

        if token:
            self.set_token(token)

    async def request(self, method: str, path: str, **kwargs) -> Any:
        extensions = kwargs.pop('extensions', {})
        extensions['sni_hostname'] = self.SNI

        response = await self._client.request(method, path, extensions=extensions, **kwargs)

        self.last_response = response

        if response.is_redirect:
            # Unknown endpoints redirect to the login page: bad path, or bad token.
            location = response.headers.get('Location', '?')
            target = f'{method} {self.base_url.path}{path}'
            problem = f'{response.status_code} redirect to {location} for {target}'
            raise LablinkApiError(
                f'{problem}: unknown endpoint, or token rejected',
                status_code=response.status_code,
                response=response,
            )

        if response.is_error or response.status_code == MULTI_STATUS:
            self.raise_from_response(response)

        return response

    async def get(self, path: str, **kwargs) -> Any:
        return await self.request('GET', path, **kwargs)

    async def post(self, path: str, **kwargs) -> Any:
        return await self.request('POST', path, **kwargs)

    async def delete(self, path: str, **kwargs) -> Any:
        return await self.request('DELETE', path, **kwargs)

    @property
    def authenticated(self) -> bool:
        return self._token is not None

    def set_token(self, token: str) -> None:
        """Store the token; applied to every subsequent request."""
        self._token = token
        self._client.headers['Authorization'] = f'Bearer {token}'

    async def close(self) -> None:
        await self._client.aclose()

    def raise_from_response(self, response: httpx2.Response) -> None:
        """Generates error from response."""
        try:
            data = response.json()
        except JSONDecodeError:
            # Plain-text answers (hub stack traces) still say something useful.
            lines = response.text.strip().splitlines()
            detail = lines[0][:120] if lines else response.reason_phrase
            raise _api_error(response, f'{response.status_code} {detail}')

        if isinstance(data, list):
            # One entry per instrument, raise on the first error.
            for entry in data:
                if isinstance(entry, dict) and 'exceptionMessage' in entry:
                    raise build_error(entry)
            return

        if isinstance(data, dict) and 'exceptionMessage' in data:
            raise build_error(data)

        raise _api_error(response, _body_message(data, response))
