from collections.abc import (
    Awaitable as _Awaitable,
    Callable as _Callable,
    Iterable as _Iterable,
    Sequence as _Sequence,
)
from typing import Any as _Any, TypedDict as _TypedDict, Unpack as _Unpack

from aiohttp import (
    BasicAuth as _BasicAuth,
    ClientMiddlewareType as _ClientMiddlewareType,
    ClientRequest as _ClientRequest,
    ClientResponse,
    ClientSession,
    ClientTimeout,
    ClientWebSocketResponse as _ClientWebSocketResponse,
    HttpVersion as _HttpVersion,
    TCPConnector,
    ThreadedResolver,
    TraceConfig as _TraceConfig,
)
from aiohttp.client import (
    AbstractCookieJar as _AbstractCookieJar,
    Fingerprint as _Fingerprint,
    Query as _Query,
    SSLContext as _SSLContext,
    UploadTracker as _UploadTracker,
)
from aiohttp.typedefs import (
    JSONBytesEncoder as _JSONBytesEncoder,
    JSONEncoder as _JSONEncoder,
    LooseCookies as _LooseCookies,
    LooseHeaders as _LooseHeaders,
    StrOrURL as _StrOrURL,
)

from aiohutils import logger as _logger


class ClientSessionKwargs(_TypedDict, total=False):
    base_url: _StrOrURL | None
    cookies: _LooseCookies | None
    headers: _LooseHeaders | None
    proxy: _StrOrURL | None
    proxy_auth: _BasicAuth | None
    skip_auto_headers: _Iterable[str] | None
    auth: _BasicAuth | None
    json_serialize: _JSONEncoder
    json_serialize_bytes: _JSONBytesEncoder | None
    request_class: type[_ClientRequest]
    response_class: type[ClientResponse]
    ws_response_class: type[_ClientWebSocketResponse]
    version: _HttpVersion
    cookie_jar: _AbstractCookieJar | None
    connector_owner: bool
    raise_for_status: bool | _Callable[[ClientResponse], _Awaitable[None]]
    read_timeout: float
    conn_timeout: float | None
    auto_decompress: bool
    trust_env: bool
    requote_redirect_url: bool
    trace_configs: list[_TraceConfig] | None
    read_bufsize: int
    max_line_size: int
    max_field_size: int
    max_headers: int
    fallback_charset_resolver: _Callable[[ClientResponse, bytes], str]
    middlewares: _Sequence[_ClientMiddlewareType]
    ssl_shutdown_timeout: float | None


class RequestOptions(_TypedDict, total=False):
    params: _Query
    data: _Any
    json: _Any
    cookies: _LooseCookies | None
    headers: _LooseHeaders | None
    skip_auto_headers: _Iterable[str] | None
    auth: _BasicAuth | None
    allow_redirects: bool
    max_redirects: int
    compress: str | bool | None
    chunked: bool | None
    expect100: bool
    raise_for_status: (
        None | bool | _Callable[[ClientResponse], _Awaitable[None]]
    )
    read_until_eof: bool
    proxy: _StrOrURL | None
    proxy_auth: _BasicAuth | None
    timeout: 'ClientTimeout | None'
    ssl: _SSLContext | bool | _Fingerprint
    server_hostname: str | None
    proxy_headers: _LooseHeaders | None
    trace_request_ctx: object
    read_bufsize: int | None
    auto_decompress: bool | None
    max_line_size: int | None
    max_field_size: int | None
    max_headers: int | None
    middlewares: _Sequence[_ClientMiddlewareType] | None
    upload_tracker: _UploadTracker | None


_warned = set()


class SessionManager:
    __slots__ = (
        '_session',
        'client_session_kwargs',
        'connector',
        'timeout',
    )

    def __init__(
        self,
        connector: _Callable[[], TCPConnector | None] = lambda: TCPConnector(
            ttl_dns_cache=60 * 60 * 24, resolver=ThreadedResolver()
        ),
        timeout: ClientTimeout | None = ClientTimeout(
            total=60,
            connect=30,
            sock_read=20,
            sock_connect=15,
        ),
        **client_session_kwargs: _Unpack[ClientSessionKwargs],
    ) -> None:
        self.connector = connector
        self.timeout = timeout
        self.client_session_kwargs = client_session_kwargs
        self._session: ClientSession | None = None

    @property
    def session(self) -> ClientSession:
        session = self._session
        if session is not None:
            return session
        session = self._session = ClientSession(
            connector=self.connector(),
            timeout=self.timeout,
            **self.client_session_kwargs,
        )
        return session

    async def aclose(self) -> None:
        session = self._session
        if session is not None:
            await session.close()

    @staticmethod
    def _check_response(response: ClientResponse) -> None:
        response.raise_for_status()
        if not (hist := response.history):
            return
        if (url := str(response.url)) in _warned:
            return
        _logger.warning(f'redirection from {hist[0].url} to {url}')
        _warned.add(url)

    async def request(
        self,
        method: str,
        url: str,
        *,
        retry: int = 3,
        **kwargs: _Unpack[RequestOptions],
    ) -> ClientResponse:
        while True:
            try:
                resp = await self.session.request(method, url, **kwargs)
                self._check_response(resp)
                return resp
            except OSError:
                retry -= 1
                if retry >= 0:
                    continue
                raise
