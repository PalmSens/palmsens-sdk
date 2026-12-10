from __future__ import annotations

import pytest

from pypalmsens import lablink


@pytest.mark.asyncio
async def test_get_info(lablink_url: str):
    instance = lablink.Instance(lablink_url)
    assert instance.info is None

    info = await instance.get_info()
    assert info.name
    assert info.version
    assert info.serial_number
    assert instance.info == info
