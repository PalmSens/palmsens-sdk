from __future__ import annotations

import os

import pytest


@pytest.fixture(scope='session')
def lablink_url() -> str:
    """Base URL of a running lablink server."""
    return os.environ['LABLINK_URL']
