from inspect import signature

from aiohttp import ClientSession
from aiohttp.client import _RequestOptions

from aiohutils import session


def test_request_options() -> None:
    actual = session.RequestOptions.__annotations__
    expected = _RequestOptions.__annotations__

    assert actual.keys() == expected.keys()

    assert (
        actual['params'] == 'dict[str, _Any]'
        or actual['params'] == dict[str, session._Any]
    )


def test_client_session_kwargs() -> None:
    actual = session.ClientSessionKwargs.__annotations__
    expected = signature(ClientSession.__init__).parameters

    assert actual.keys() <= expected.keys()
