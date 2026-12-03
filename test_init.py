from inspect import signature

from aiohttp import ClientSession
from aiohttp.client import _RequestOptions

from aiohutils import session


def test_request_options() -> None:
    actual = session.RequestOptions.__annotations__.copy()
    expected = _RequestOptions.__annotations__.copy()

    # aiohttp includes its internal _SENTINEL type in the timeout annotation,
    # while aiohutils intentionally exposes only ClientTimeout | None.
    assert actual.keys() == expected.keys()

    actual.pop('timeout')
    expected.pop('timeout')

    assert actual == expected


def test_client_session_kwargs() -> None:
    actual = session.ClientSessionKwargs.__annotations__
    expected = signature(ClientSession.__init__).parameters

    assert actual.keys() <= expected.keys()
