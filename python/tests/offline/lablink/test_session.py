from __future__ import annotations

import pytest

from pypalmsens.lablink import Instrument, Session


@pytest.mark.parametrize(
    ('base_url', 'expected'),
    [
        ('http://127.0.0.1:5000', 'http://127.0.0.1:5000/hub'),
        ('http://127.0.0.1:5000/', 'http://127.0.0.1:5000/hub'),
        ('https://lablink.example.com', 'https://lablink.example.com/hub'),
    ],
)
def test_session_signalr_url(base_url: str, expected: str) -> None:
    session = Session(base_url, token='x')
    assert session.get_signalr_url() == expected


def test_instrument_signalr_url() -> None:
    session = Session('http://127.0.0.1:5000', token='x')
    instrument = Instrument(serial_number='ES4LR20B0008', session=session)
    assert instrument.get_signalr_url() == (
        'http://127.0.0.1:5000/hub?instrumentId=ES4LR20B0008'
    )
