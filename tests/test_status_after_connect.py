"""After connecting, the status is only valid once the machine sets bit 150 ("protocol initialized")."""

from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from py_jura.encoder import encdec
from py_jura.exceptions import MachineBlockedError, MachineNotReadyError
from py_jura.machine import JuraMachine
from py_jura.machines import MACHINES
from py_jura.products import Product

_KEY = 0x2A
# Recorded from an E8 right after connecting: only bit 149 is set
_EMPTY = encdec(bytes.fromhex("2a00000000000000000000000000000000000004"), _KEY)
# fill_water (bit 1), energy_safe (bit 36), active_rf_filter (bit 37) and protocol initialized (bit 150)
_FILLED = bytearray(20)
_FILLED[0] = _KEY
_FILLED[1] = 0b0100_0000
_FILLED[5] = 0b0000_1100
_FILLED[19] = 0b0000_0110
_FILL_WATER = encdec(bytes(_FILLED), _KEY)


class FakeClock:
    def __init__(self) -> None:
        self.now = 1000.0

    def time(self) -> float:
        return self.now

    async def sleep(self, seconds: float) -> None:
        self.now += seconds


@pytest.fixture
def clock():
    fake = FakeClock()
    loop = MagicMock()
    loop.time = fake.time
    with (
        patch("py_jura.machine.asyncio.get_running_loop", return_value=loop),
        patch("py_jura._connection.asyncio.get_running_loop", return_value=loop),
        patch("py_jura.machine.asyncio.sleep", fake.sleep),
    ):
        yield fake


def _machine(clock: FakeClock, replies: list[bytes], connected_ago: float) -> JuraMachine:
    m = JuraMachine("AA:BB:CC:DD:EE:FF")
    m._key = _KEY
    m._machine_def = MACHINES[15084]
    m._connected_at = clock.now - connected_ago
    client = MagicMock()
    client.is_connected = True
    client.write_gatt_char = AsyncMock()
    client.read_gatt_char = AsyncMock(side_effect=lambda _uuid: replies.pop(0) if len(replies) > 1 else replies[0])
    m._client = client
    return m


async def test_waits_for_the_real_status(clock):
    m = _machine(clock, [_EMPTY] * 11 + [_FILL_WATER], connected_ago=0.2)
    status = await m.get_status()
    assert [a.key for a in status.alerts] == ["fill_water", "energy_safe", "active_rf_filter"]
    assert clock.now - m._connected_at < 8


async def test_waits_for_the_real_status_and_flags_it(clock):
    m = _machine(clock, [_EMPTY] * 11 + [_FILL_WATER], connected_ago=0.2)
    assert (await m.get_status()).initialized is True


async def test_gives_up_waiting_and_says_so(clock):
    m = _machine(clock, [_EMPTY], connected_ago=0.2)
    status = await m.get_status()
    assert status.initialized is False
    assert status.alerts == []
    assert clock.now - m._connected_at == pytest.approx(20, abs=0.6)


async def test_a_slow_machine_is_waited_for(clock):
    # Over 76 connections to an E8, the bit took 8.5 s on average and up to 10.5 s
    m = _machine(clock, [_EMPTY] * 25 + [_FILL_WATER], connected_ago=0.2)
    assert (await m.get_status()).initialized is True


async def test_no_wait_on_an_older_connection(clock):
    m = _machine(clock, [_EMPTY], connected_ago=30)
    start = clock.now
    assert (await m.get_status()).initialized is False
    assert clock.now == start
    assert m._client.read_gatt_char.await_count == 1


async def test_no_wait_when_initialized(clock):
    m = _machine(clock, [_FILL_WATER], connected_ago=0.1)
    await m.get_status()
    assert m._client.read_gatt_char.await_count == 1


async def test_no_drink_while_the_water_tank_is_out(clock):
    """The bug that mattered: an empty status let a drink through."""
    m = _machine(clock, [_EMPTY] * 5 + [_FILL_WATER], connected_ago=0.2)
    with pytest.raises(MachineBlockedError):
        await m.brew(Product.ESPRESSO)
    m._client.write_gatt_char.assert_not_awaited()


async def test_no_drink_before_the_machine_is_initialized(clock):
    m = _machine(clock, [_EMPTY], connected_ago=0.2)
    with pytest.raises(MachineNotReadyError):
        await m.brew(Product.ESPRESSO)
    m._client.write_gatt_char.assert_not_awaited()


async def test_connecting_starts_the_clock(clock):
    from bleak.backends.device import BLEDevice

    client = MagicMock()
    client.is_connected = True
    client.write_gatt_char = AsyncMock()
    client.disconnect = AsyncMock()
    with patch("py_jura._connection.establish_connection", AsyncMock(return_value=client)):
        m = JuraMachine.from_ble_device(BLEDevice("AA:BB:CC:DD:EE:FF", "TT214H", None), None, article_number=15084)
        async with m:
            assert m._connected_at == clock.now


@pytest.mark.parametrize("read", ["get_stats", "get_daily_stats", "get_maintenance"])
async def test_no_statistics_request_before_the_machine_is_initialized(clock, read):
    m = _machine(clock, [_EMPTY], connected_ago=0.2)
    with pytest.raises(MachineNotReadyError):
        await getattr(m, read)()
    m._client.write_gatt_char.assert_not_awaited()


async def test_statistics_are_requested_once_the_machine_is_initialized(clock):
    m = _machine(clock, [_EMPTY] * 11 + [_FILL_WATER], connected_ago=0.2)
    reads_before_request: list[int] = []
    m._client.write_gatt_char.side_effect = lambda *_args, **_kwargs: reads_before_request.append(
        m._client.read_gatt_char.await_count
    )
    with patch.object(m, "_poll_stats_ready"):
        await m.get_stats()
    assert reads_before_request == [12]
