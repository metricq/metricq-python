# Copyright (c) 2020, ZIH,
# Technische Universitaet Dresden,
# Federal Republic of Germany
#
# All rights reserved.
#
# Redistribution and use in source and binary forms, with or without modification,
# are permitted provided that the following conditions are met:
#
#     * Redistributions of source code must retain the above copyright notice,
#       this list of conditions and the following disclaimer.
#     * Redistributions in binary form must reproduce the above copyright notice,
#       this list of conditions and the following disclaimer in the documentation
#       and/or other materials provided with the distribution.
#     * Neither the name of metricq nor the names of its contributors
#       may be used to endorse or promote products derived from this software
#       without specific prior written permission.
#
# THIS SOFTWARE IS PROVIDED BY THE COPYRIGHT HOLDERS AND CONTRIBUTORS
# "AS IS" AND ANY EXPRESS OR IMPLIED WARRANTIES, INCLUDING, BUT NOT
# LIMITED TO, THE IMPLIED WARRANTIES OF MERCHANTABILITY AND FITNESS FOR
# A PARTICULAR PURPOSE ARE DISCLAIMED. IN NO EVENT SHALL THE COPYRIGHT OWNER OR
# CONTRIBUTORS BE LIABLE FOR ANY DIRECT, INDIRECT, INCIDENTAL, SPECIAL,
# EXEMPLARY, OR CONSEQUENTIAL DAMAGES (INCLUDING, BUT NOT LIMITED TO,
# PROCUREMENT OF SUBSTITUTE GOODS OR SERVICES; LOSS OF USE, DATA, OR
# PROFITS; OR BUSINESS INTERRUPTION) HOWEVER CAUSED AND ON ANY THEORY OF
# LIABILITY, WHETHER IN CONTRACT, STRICT LIABILITY, OR TORT (INCLUDING
# NEGLIGENCE OR OTHERWISE) ARISING IN ANY WAY OUT OF THE USE OF THIS
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from metricq import Client, Source


def fake_connection(*, exchange_exists: bool) -> MagicMock:
    channel = MagicMock()
    channel.close = AsyncMock()
    channel.declare_queue = AsyncMock(return_value=MagicMock())
    channel.declare_exchange = AsyncMock(
        side_effect=None if exchange_exists else RuntimeError("no exchange")
    )

    connection = MagicMock()
    connection.channel = AsyncMock(return_value=channel)
    connection.close = AsyncMock()
    return connection


async def test_failed_connect_closes_connection() -> None:
    # The manager has not declared its exchanges yet: connect() fails after the
    # management connection and the exclusive RPC queue have already been set up.
    connection = fake_connection(exchange_exists=False)

    with patch(
        "metricq.agent.aio_pika.connect_robust", AsyncMock(return_value=connection)
    ):
        with pytest.raises(RuntimeError, match="no exchange"):
            async with Client(token="test", url="amqp://localhost"):
                pytest.fail("connect() should have failed")

    connection.close.assert_awaited_once()


class DummySource(Source):
    async def task(self) -> None:
        pass


async def test_source_teardown_without_started_task() -> None:
    # connect() can fail before the task is started, teardown must still work then.
    source = DummySource(token="test", url="amqp://localhost")
    await source.teardown()
