from __future__ import annotations

import os

import pytest


@pytest.fixture(scope='session')
def dev_server() -> str:
    """Base URL of a running lablink server."""
    return os.environ['DEV_SERVER']
