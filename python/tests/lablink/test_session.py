from __future__ import annotations

import pytest
import pytest_asyncio

from pypalmsens import lablink


@pytest_asyncio.fixture(scope='module', loop_scope='module')
async def session(lablink_url: str) -> lablink.Session:
    return await lablink.Instance(lablink_url).login('test', 'test')


@pytest.mark.asyncio(loop_scope='module')
async def test_get_info(session: lablink.Session):
    info = await session.get_info()

    assert info.name
    assert session.info == info


@pytest.mark.asyncio(loop_scope='module')
async def test_list_users(session: lablink.Session):
    users = await session.list_users()

    assert users
    assert all(user.guid and user.name for user in users)


@pytest.mark.asyncio(loop_scope='module')
async def test_user_lifecycle(lablink_url: str, session: lablink.Session):
    username = 'snakeymcsnakeface'
    password = 'badpassword'

    # Remove any leftover from a previous interrupted run.
    for user in [u for u in await session.list_users() if u.name == username]:
        await session.delete_user(user)

    instance = lablink.Instance(lablink_url)
    await instance.register_new_user(username, password)

    created = [u for u in await session.list_users() if u.name == username]
    assert len(created) == 1
    new_user = created[0]

    try:
        snake = await instance.login(username, password)
        assert snake.token
    finally:
        await session.delete_user(new_user)

    assert new_user.guid not in {user.guid for user in await session.list_users()}
