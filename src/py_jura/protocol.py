"""
BLE protocol constants and command builders for JURA coffee machines.

All UUIDs are from the JURA Smart Control BLE service.
Reference: Jutta-Proto/protocol-bt-cpp - CoffeeMaker.cpp
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import replace
from datetime import date
from enum import IntEnum

from py_jura.encoder import encdec
from py_jura.models import AdvertisementInfo
from py_jura.products import ProductDefinition, Temperature


class StatMode(IntEnum):
    """Statistics request modes for the STATISTICS_COMMAND characteristic."""

    PRODUCT_COUNTERS = 1
    MAINTENANCE_COUNTER = 4
    MAINTENANCE_PERCENT = 8
    DAILY_COUNTERS = 16


# ---------------------------------------------------------------------------
# BLE identifiers
# ---------------------------------------------------------------------------

JURA_MANUFACTURER_ID = 0x00AB
JURA_PIN_MANUFACTURER_ID = 0x00AC  # advertised instead of 0x00AB when a PIN is set

# Smart Connect dongles use a fixed key: J.O.E. 5 hardcodes it instead of reading the advertisement.
DEFAULT_KEY = 0x2A

SERVICE_UUID = "5a401523-ab2e-2548-c435-08c300000710"

ABOUT_MACHINE_UUID = "5a401531-ab2e-2548-c435-08c300000710"
MACHINE_STATUS_UUID = "5a401524-ab2e-2548-c435-08c300000710"
BARISTA_MODE_UUID = "5a401530-ab2e-2548-c435-08c300000710"
PRODUCT_PROGRESS_UUID = "5a401527-ab2e-2548-c435-08c300000710"
P_MODE_UUID = "5a401529-ab2e-2548-c435-08c300000710"
P_MODE_READ_UUID = "5a401538-ab2e-2548-c435-08c300000710"
START_PRODUCT_UUID = "5a401525-ab2e-2548-c435-08c300000710"
STATISTICS_COMMAND_UUID = "5a401533-ab2e-2548-c435-08c300000710"
STATISTICS_DATA_UUID = "5a401534-ab2e-2548-c435-08c300000710"
UPDATE_PRODUCT_UUID = "5a401528-ab2e-2548-c435-08c300000710"

UART_SERVICE_UUID = "5a401623-ab2e-2548-c435-08c300000710"
UART_RX_UUID = "5a401624-ab2e-2548-c435-08c300000710"
UART_TX_UUID = "5a401625-ab2e-2548-c435-08c300000710"

# ---------------------------------------------------------------------------
# Raw P_MODE payloads (before key injection and encoding)
# ---------------------------------------------------------------------------

_HEARTBEAT_PAYLOAD = bytes([0x00, 0x7F, 0x80])
_DISCONNECT_PAYLOAD = bytes([0x00, 0x7F, 0x81])
_SHUTDOWN_PAYLOAD = bytes([0x00, 0x46, 0x02])
_PIN_PREFIX = bytes([0x00, 0x7F, 0x82])

# ---------------------------------------------------------------------------
# Command builders
# ---------------------------------------------------------------------------


def _encode_command(data: bytearray, key: int, override_key: bool) -> bytes:
    """Set byte[0] to key, optionally byte[-1], then encode."""
    data[0] = key
    if override_key:
        data[-1] = key
    return encdec(bytes(data), key)


def build_brew_command(
    product_def: ProductDefinition,
    key: int,
    strength: int | None = None,
    water_ml: int | None = None,
    temperature: Temperature | None = None,
    milk_ml: int | None = None,
    milk_break_ml: int | None = None,
) -> bytes:
    """
    Build and encode an 18-byte brew command for START_PRODUCT characteristic.

    Unset options fall back to the product's defaults. The caller is
    responsible for validating option values before calling this function.

    Wire encoding:
      - Strength:    wire = value (direct)
      - Water/milk:  wire = ml // step
      - Temperature: wire = temperature.value
    """
    data = bytearray(18)

    # byte[0] will be set to key by _encode_command
    data[1] = product_def.product.value

    if product_def.strength is not None:
        val = strength if strength is not None else product_def.strength.default
        data[product_def.strength.arg] = val

    if product_def.water is not None:
        ml = water_ml if water_ml is not None else product_def.water.default
        data[product_def.water.arg] = ml // product_def.water.step

    if product_def.temperature is not None:
        temp = temperature if temperature is not None else product_def.temperature.default
        data[product_def.temperature.arg] = temp.value

    if product_def.milk is not None:
        ml = milk_ml if milk_ml is not None else product_def.milk.default
        data[product_def.milk.arg] = ml // product_def.milk.step

    if product_def.milk_break is not None:
        ml = milk_break_ml if milk_break_ml is not None else product_def.milk_break.default
        data[product_def.milk_break.arg] = ml // product_def.milk_break.step

    return _encode_command(data, key, override_key=True)


def build_heartbeat_command(key: int) -> bytes:
    """Build the stay-in-BLE heartbeat command for P_MODE characteristic."""
    return _encode_command(bytearray(_HEARTBEAT_PAYLOAD), key, override_key=False)


def build_disconnect_command(key: int) -> bytes:
    """Build the graceful disconnect command for P_MODE characteristic."""
    return _encode_command(bytearray(_DISCONNECT_PAYLOAD), key, override_key=False)


def build_shutdown_command(key: int) -> bytes:
    """Build the machine shutdown command for P_MODE characteristic."""
    return _encode_command(bytearray(_SHUTDOWN_PAYLOAD), key, override_key=False)


def build_pin_command(key: int, pin: str) -> bytes:
    """
    Build the PIN authorization command for P_MODE characteristic.

    The PIN (1 to 4 decimal digits) is sent as a big-endian 16-bit number.
    Raises ValueError if the PIN is malformed.
    """
    if not (pin.isascii() and pin.isdigit() and len(pin) <= 4):
        raise ValueError("PIN must consist of 1 to 4 decimal digits.")
    return _encode_command(bytearray(_PIN_PREFIX + int(pin).to_bytes(2, "big")), key, override_key=False)


def build_cancel_brew_command(key: int) -> bytes:
    """Build the brew cancellation command for UPDATE_PRODUCT characteristic."""
    return _encode_command(bytearray([0x00, 0xFF]), key, override_key=False)


def build_lock_command(key: int) -> bytes:
    """Build the screen lock command for BARISTA_MODE characteristic."""
    return _encode_command(bytearray([0x00, 0x01]), key, override_key=False)


def build_unlock_command(key: int) -> bytes:
    """Build the screen unlock command for BARISTA_MODE characteristic."""
    return _encode_command(bytearray([0x00, 0x00]), key, override_key=False)


def build_stats_command(key: int, mode: StatMode) -> bytes:
    """
    Build a 5-byte statistics request command for STATISTICS_COMMAND characteristic.

    Wire format (before encoding):
      byte[0]    = key  (set by _encode_command)
      bytes[1:3] = mode, big-endian
      bytes[3:5] = for product counters a mask with one bit per 4 product codes (all set
                   here), otherwise 0x01 0x00 as sent by the J.O.E. app
    """
    is_product_mode = mode in (StatMode.PRODUCT_COUNTERS, StatMode.DAILY_COUNTERS)
    selection = b"\xff\xff" if is_product_mode else b"\x01\x00"
    return _encode_command(bytearray(b"\x00" + int(mode).to_bytes(2, "big") + selection), key, override_key=False)


# ---------------------------------------------------------------------------
# Advertisement parsing
# ---------------------------------------------------------------------------


def _parse_date(value: int) -> date | None:
    """Decode a packed date: 7 bits year since 1990, 4 bits month, 5 bits day."""
    try:
        return date((value >> 9) + 1990, (value >> 5) & 0x0F, value & 0x1F)
    except ValueError:
        return None


def parse_manufacturer_data(manufacturer_data: Mapping[int, bytes]) -> AdvertisementInfo | None:
    """
    Parse the JURA entry of a BLE advertisement's manufacturer data.

    Layout (multi-byte values are little-endian):
      byte[0]       encryption key
      bytes[1:3]    BlueFrog major, minor version
      byte[3]       bootloader version
      bytes[4:6]    article number
      bytes[6:8]    machine number
      bytes[8:10]   serial number
      bytes[10:14]  two packed production dates
      byte[14]      tablet protocol level
      byte[15]      feature flags

    Returns None if there is no JURA entry or it is too short to identify the machine.
    """
    pin_required = JURA_MANUFACTURER_ID not in manufacturer_data
    data = manufacturer_data.get(JURA_PIN_MANUFACTURER_ID if pin_required else JURA_MANUFACTURER_ID)
    if data is None or len(data) < 6:
        return None

    def u16(offset: int) -> int:
        return int.from_bytes(data[offset : offset + 2], byteorder="little")

    info = AdvertisementInfo(
        key=data[0],
        article_number=u16(4),
        pin_required=pin_required,
        bluefrog_version=f"{data[1]}.{data[2]}",
        bootloader_version=data[3],
    )
    if len(data) < 16:
        return info
    return replace(
        info,
        machine_number=u16(6),
        serial_number=u16(8),
        production_date=_parse_date(u16(10)),
        secondary_production_date=_parse_date(u16(12)),
        tablet_protocol_level=data[14],
        feature_flags=data[15],
    )


# ---------------------------------------------------------------------------
# Status parsing
# ---------------------------------------------------------------------------


def parse_alert_bits(data: bytes, key: int) -> list[int]:
    """
    Decode a MACHINE_STATUS characteristic payload and return active alert bits.

    The data is first decoded with encdec, then each bit (except byte 0)
    is checked MSB-first. Returns a list of active bit indices.
    """
    decoded = encdec(data, key)
    active: list[int] = []
    for i in range((len(decoded) - 1) * 8):
        byte_offset = (i >> 3) + 1
        bit_offset = 7 - (i & 0b111)
        if byte_offset < len(decoded) and (decoded[byte_offset] >> bit_offset) & 1:
            active.append(i)
    return active
