"""Tests for advertisement parsing, key fallback and PIN handling during connect."""

from __future__ import annotations

import asyncio
from datetime import date
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from bleak.backends.device import BLEDevice
from bleak.backends.scanner import AdvertisementData
from bleak.exc import BleakError

from py_jura.encoder import encdec
from py_jura.exceptions import InvalidPinError, MachineDisconnectedError, MachineNotFoundError
from py_jura.machine import JuraMachine
from py_jura.protocol import (
    DEFAULT_KEY,
    JURA_MANUFACTURER_ID,
    JURA_PIN_MANUFACTURER_ID,
    P_MODE_UUID,
    build_pin_command,
    parse_manufacturer_data,
)

_ADDRESS = "AA:BB:CC:DD:EE:FF"

# Scan response captured from a JURA E8 (article 15084, BlueFrog V05.08F)
_E8_DATA = bytes.fromhex("2a050803ec3a7cbd07009738703801000000000000000000000000")


def _adv(manufacturer_data: dict[int, bytes]) -> AdvertisementData:
    return AdvertisementData(
        local_name="TT214H BlueFrog",
        manufacturer_data=manufacturer_data,
        service_data={},
        service_uuids=[],
        platform_data=(),
        rssi=-60,
        tx_power=None,
    )


def _device() -> BLEDevice:
    return BLEDevice(_ADDRESS, "TT214H BlueFrog", None)


class TestParseManufacturerData:
    def test_real_e8_capture(self):
        info = parse_manufacturer_data({JURA_MANUFACTURER_ID: _E8_DATA})
        assert info is not None
        assert info.key == 0x2A
        assert info.article_number == 15084
        assert info.bluefrog_version == "5.8"
        assert info.bootloader_version == 3
        assert info.machine_number == 48508
        assert info.serial_number == 7
        assert info.production_date == date(2018, 4, 23)
        assert info.secondary_production_date == date(2018, 3, 16)
        assert info.tablet_protocol_level == 1
        assert info.feature_flags == 0

    def test_normal_company_id_means_no_pin(self):
        info = parse_manufacturer_data({JURA_MANUFACTURER_ID: _E8_DATA})
        assert info is not None
        assert info.pin_required is False

    def test_pin_company_id_means_pin_required(self):
        info = parse_manufacturer_data({JURA_PIN_MANUFACTURER_ID: _E8_DATA})
        assert info is not None
        assert info.pin_required is True
        assert info.article_number == 15084

    def test_short_data_leaves_optional_fields_empty(self):
        info = parse_manufacturer_data({JURA_MANUFACTURER_ID: _E8_DATA[:6]})
        assert info is not None
        assert info.article_number == 15084
        assert info.serial_number is None
        assert info.production_date is None
        assert info.feature_flags is None

    def test_invalid_date_is_none(self):
        data = bytearray(_E8_DATA)
        data[10:12] = b"\x00\x00"
        info = parse_manufacturer_data({JURA_MANUFACTURER_ID: bytes(data)})
        assert info is not None
        assert info.production_date is None

    @pytest.mark.parametrize("data", [{}, {0x004C: _E8_DATA}, {JURA_MANUFACTURER_ID: b"\x2a\x05"}])
    def test_unusable_data_returns_none(self, data):
        assert parse_manufacturer_data(data) is None


class TestPinCommand:
    def test_pin_is_sent_as_two_byte_number(self):
        assert encdec(build_pin_command(0x2A, "1234"), 0x2A) == bytes([0x2A, 0x7F, 0x82, 0x04, 0xD2])

    def test_leading_zeros(self):
        assert encdec(build_pin_command(0x2A, "0007"), 0x2A) == bytes([0x2A, 0x7F, 0x82, 0x00, 0x07])

    @pytest.mark.parametrize("pin", ["", "12a4", "12345", "-123", "١٢٣٤"])
    def test_rejects_malformed_pin(self, pin):
        with pytest.raises(ValueError):
            build_pin_command(0x2A, pin)


@pytest.fixture
def client():
    mock = MagicMock()
    mock.is_connected = True
    mock.write_gatt_char = AsyncMock()
    mock.disconnect = AsyncMock()
    with patch("py_jura._connection.establish_connection", AsyncMock(return_value=mock)):
        yield mock


def _decoded_writes(client: MagicMock) -> list[bytes]:
    return [encdec(c.args[1], 0x2A) for c in client.write_gatt_char.await_args_list if c.args[0] == P_MODE_UUID]


class TestConnect:
    async def test_advertisement_is_exposed(self, client):
        machine = JuraMachine.from_ble_device(_device(), _adv({JURA_MANUFACTURER_ID: _E8_DATA}))
        async with machine:
            assert machine.advertisement is not None
            assert machine.advertisement.serial_number == 7

    async def test_known_article_number_replaces_missing_manufacturer_data(self, client):
        machine = JuraMachine.from_ble_device(_device(), _adv({}), article_number=15084)
        async with machine:
            assert machine.display_name == "E8"
            assert machine._key == DEFAULT_KEY
            assert machine.advertisement is None

    async def test_known_article_number_works_without_any_advertisement(self, client):
        async with JuraMachine.from_ble_device(_device(), None, article_number=15084) as machine:
            assert machine.article_number == 15084

    async def test_advertised_values_win_over_known_article_number(self, client):
        adv = _adv({JURA_MANUFACTURER_ID: _E8_DATA})
        async with JuraMachine.from_ble_device(_device(), adv, article_number=15247) as machine:
            assert machine.article_number == 15084

    async def test_missing_data_without_article_number_raises(self, client):
        with pytest.raises(MachineNotFoundError):
            async with JuraMachine.from_ble_device(_device(), _adv({})):
                pass

    async def test_no_pin_command_without_pin(self, client):
        async with JuraMachine.from_ble_device(_device(), _adv({JURA_MANUFACTURER_ID: _E8_DATA})):
            pass
        assert all(w[2] != 0x82 for w in _decoded_writes(client))

    async def test_pin_is_sent_before_anything_else(self, client):
        adv = _adv({JURA_PIN_MANUFACTURER_ID: _E8_DATA})
        async with JuraMachine.from_ble_device(_device(), adv, pin="1234"):
            pass
        assert _decoded_writes(client)[0] == bytes([0x2A, 0x7F, 0x82, 0x04, 0xD2])

    async def test_missing_pin_raises(self, client):
        with pytest.raises(InvalidPinError):
            async with JuraMachine.from_ble_device(_device(), _adv({JURA_PIN_MANUFACTURER_ID: _E8_DATA})):
                pass

    async def test_rejected_pin_raises_and_disconnects(self, client):
        client.write_gatt_char.side_effect = BleakError("write not permitted")
        adv = _adv({JURA_PIN_MANUFACTURER_ID: _E8_DATA})
        with pytest.raises(InvalidPinError):
            async with JuraMachine.from_ble_device(_device(), adv, pin="9999"):
                pass
        client.disconnect.assert_awaited()

    async def test_link_dropped_during_pin_is_not_a_rejected_pin(self, client):
        async def drop(*_args, **_kwargs):
            client.is_connected = False
            raise BleakError("disconnected")

        client.write_gatt_char.side_effect = drop
        adv = _adv({JURA_PIN_MANUFACTURER_ID: _E8_DATA})
        with pytest.raises(MachineDisconnectedError):
            async with JuraMachine.from_ble_device(_device(), adv, pin="1234"):
                pass

    async def test_timeout_during_pin_closes_the_connection(self, client):
        async def hang(*_args, **_kwargs):
            await asyncio.Event().wait()

        client.write_gatt_char.side_effect = hang
        adv = _adv({JURA_PIN_MANUFACTURER_ID: _E8_DATA})
        with pytest.raises(TimeoutError):
            async with asyncio.timeout(0.01), JuraMachine.from_ble_device(_device(), adv, pin="1234"):
                pass
        client.disconnect.assert_awaited()

    def test_malformed_pin_fails_early(self):
        with pytest.raises(ValueError):
            JuraMachine(_ADDRESS, pin="abcd")

    @pytest.mark.parametrize("hanging", ["goodbye", "disconnect"])
    async def test_leaving_is_quick_when_the_machine_has_vanished(self, client, hanging):
        async def hang(*_args, **_kwargs):
            await asyncio.Event().wait()

        with (
            patch("py_jura._connection._GOODBYE_TIMEOUT", 0.01),
            patch("py_jura._connection._DISCONNECT_TIMEOUT", 0.01),
        ):
            async with asyncio.timeout(1):
                async with JuraMachine.from_ble_device(_device(), None, article_number=15084) as machine:
                    (client.write_gatt_char if hanging == "goodbye" else client.disconnect).side_effect = hang
        client.disconnect.assert_awaited()
        assert machine._disconnecting is False

    async def test_pin_is_sent_again_after_reconnect(self, client):
        adv = _adv({JURA_PIN_MANUFACTURER_ID: _E8_DATA})
        async with JuraMachine.from_ble_device(_device(), adv, pin="1234") as machine:
            with patch("py_jura._connection.asyncio.sleep", AsyncMock()):
                await machine._reconnect_with_backoff()
        assert [w[2] for w in _decoded_writes(client)].count(0x82) == 2


class _FakeScanner:
    """BleakScanner stand-in that delivers a fixed sequence of advertisements on start."""

    packets: list[AdvertisementData] = []

    def __init__(self, detection_callback):
        self._callback = detection_callback

    async def __aenter__(self):
        for adv in self.packets:
            self._callback(_device(), adv)
        return self

    async def __aexit__(self, *_):
        return None


class TestScan:
    @pytest.fixture(autouse=True)
    def scanner(self):
        with (
            patch("py_jura._connection.BleakScanner", _FakeScanner),
            patch("py_jura._connection.asyncio.sleep", AsyncMock()),
        ):
            yield

    async def test_waits_for_packet_with_manufacturer_data(self):
        _FakeScanner.packets = [_adv({JURA_MANUFACTURER_ID: _E8_DATA}), _adv({})]
        _, adv = await JuraMachine(_ADDRESS)._scan()
        assert adv.manufacturer_data

    async def test_accepts_bare_packet_when_article_number_known(self):
        _FakeScanner.packets = [_adv({})]
        _, adv = await JuraMachine(_ADDRESS, article_number=15084)._scan()
        assert adv.manufacturer_data == {}

    async def test_only_bare_packets_raises_helpful_error(self):
        _FakeScanner.packets = [_adv({})]
        with pytest.raises(MachineNotFoundError, match="manufacturer data"):
            await JuraMachine(_ADDRESS)._scan()

    async def test_not_seen_raises(self):
        _FakeScanner.packets = []
        with pytest.raises(MachineNotFoundError, match="not found"):
            await JuraMachine(_ADDRESS)._scan()
