"""
Statistics tests against a fake machine that behaves like a recorded JURA E8.

After a request the status characteristic echoes the command while the machine fills the
data buffer step by step. It then changes to 0x0E followed by the mode.
"""

from __future__ import annotations

from unittest.mock import AsyncMock, patch

import pytest

from py_jura.encoder import encdec
from py_jura.exceptions import MachineDisconnectedError
from py_jura.machine import JuraMachine
from py_jura.machines import MACHINES
from py_jura.products import Product
from py_jura.protocol import (
    MACHINE_STATUS_UUID,
    STATISTICS_COMMAND_UUID,
    STATISTICS_DATA_UUID,
    StatMode,
    build_stats_command,
)

_KEY = 0x2A

# Recorded from an E8: all products requested, then the same buffer before it was completely filled
_FULL = bytes.fromhex(
    "00222100000400003d001dca00010c00ffff00ffff0000fa00ffff00ffff00003500ffff00ffff00019300ffff00002700ffff"
) + bytes(149)
_PARTIAL = _FULL[:12] + bytes(188)
_COUNTERS = bytes.fromhex("0050003c0005019c3207001f") + bytes(188)
_PERCENT = bytes.fromhex("141eff") + bytes(197)


class FakeMachine:
    """GATT client stand-in. `busy_reads` status reads return the echo before 0x0E appears."""

    is_connected = True

    def __init__(self, busy_reads: int = 5) -> None:
        self.busy_reads = busy_reads
        self.reads_left = 0
        self.command = b""
        # The previous request has finished: its status must not be mistaken for ours
        self.status = bytes([0x0E, 0x63, 0x01, _KEY, _KEY])

    async def write_gatt_char(self, uuid: str, data: bytes, response: bool) -> None:
        assert uuid == STATISTICS_COMMAND_UUID and response
        self.command = encdec(bytes(data), _KEY)
        self.reads_left = self.busy_reads

    async def read_gatt_char(self, uuid: str) -> bytes:
        if uuid == MACHINE_STATUS_UUID:
            return encdec(bytes([_KEY, *[0] * 18, 0x06]), _KEY)  # protocol initialized
        if uuid == STATISTICS_COMMAND_UUID:
            if self.reads_left > 0:
                self.reads_left -= 1
                # The first read can still show the previous request's status
                return encdec(self.status if self.reads_left == self.busy_reads - 1 else self.command, _KEY)
            self.status = bytes([0x0E, self.command[2], self.command[3], self.command[4], _KEY])
            return encdec(self.status, _KEY)
        assert uuid == STATISTICS_DATA_UUID
        done = {1: _FULL, 16: _FULL, 4: _COUNTERS, 8: _PERCENT}[self.command[2]]
        return encdec(done if self.reads_left == 0 else _PARTIAL, _KEY)


@pytest.fixture(autouse=True)
def no_sleep():
    with patch("py_jura.machine.asyncio.sleep", AsyncMock()):
        yield


def _machine(client: FakeMachine) -> JuraMachine:
    machine = JuraMachine("AA:BB:CC:DD:EE:FF")
    machine._machine_def = MACHINES[15084]
    machine._client = client  # type: ignore[assignment]
    return machine


@pytest.mark.parametrize("busy_reads", [1, 5, 40])
async def test_product_counts_are_read_only_when_complete(busy_reads):
    stats = await _machine(FakeMachine(busy_reads)).get_stats()
    assert stats.total_count == 8737
    assert stats.product_counts[Product.COFFEE] == 7626
    assert stats.product_counts[Product.CAPPUCCINO] == 268
    assert stats.product_counts[Product.HOT_WATER] == 403


async def test_maintenance():
    stats = await _machine(FakeMachine()).get_maintenance()
    assert stats.counters["cleaning"] == 80
    assert stats.counters["coffee_rinse"] == 12807
    assert stats.percentages["cleaning"] == 20
    assert stats.percentages["filter_change"] == 30


async def test_percentage_without_value_is_omitted():
    stats = await _machine(FakeMachine()).get_maintenance()
    assert "decalc" not in stats.percentages  # reported as 0xFF


async def test_raises_when_never_done():
    with pytest.raises(MachineDisconnectedError):
        await _machine(FakeMachine(busy_reads=10_000)).get_stats()


@pytest.mark.parametrize("mode", [StatMode.PRODUCT_COUNTERS, StatMode.DAILY_COUNTERS])
def test_product_request_selects_all_products(mode):
    # Bytes 3-4 are a mask with one bit per 4 product codes. Overwriting byte 4 with the key hid some products.
    assert encdec(build_stats_command(_KEY, mode), _KEY) == bytes([_KEY, 0, mode, 0xFF, 0xFF])


@pytest.mark.parametrize("mode", [StatMode.MAINTENANCE_COUNTER, StatMode.MAINTENANCE_PERCENT])
def test_maintenance_request_matches_the_app(mode):
    assert encdec(build_stats_command(_KEY, mode), _KEY) == bytes([_KEY, 0, mode, 0x01, 0x00])
