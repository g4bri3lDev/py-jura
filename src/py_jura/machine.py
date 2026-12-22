"""
JuraMachine - async context manager for JURA coffee machines over BLE.

Usage:
    async with JuraMachine("XX:XX:XX:XX:XX:XX") as machine:
        status = await machine.get_status()
        await machine.brew(Product.ESPRESSO, strength=6, water_ml=40)
"""

from __future__ import annotations

import asyncio
import logging

from bleak import BleakClient
from bleak.backends.device import BLEDevice
from bleak.backends.scanner import AdvertisementData

from py_jura._connection import _JuraConnection
from py_jura.encoder import encdec
from py_jura.exceptions import (
    MachineBlockedError,
    MachineDisconnectedError,
    MachineNotReadyError,
    UnsupportedProductError,
)
from py_jura.machines import ARTICLE_NAMES
from py_jura.models import AdvertisementInfo, BrewProgress, MachineInfo, MachineStats, MachineStatus, MaintenanceStats
from py_jura.products import Product, ProductDefinition, Temperature
from py_jura.protocol import (
    ABOUT_MACHINE_UUID,
    BARISTA_MODE_UUID,
    MACHINE_STATUS_UUID,
    P_MODE_UUID,
    PRODUCT_PROGRESS_UUID,
    START_PRODUCT_UUID,
    STATISTICS_COMMAND_UUID,
    STATISTICS_DATA_UUID,
    UPDATE_PRODUCT_UUID,
    StatMode,
    build_brew_command,
    build_cancel_brew_command,
    build_lock_command,
    build_shutdown_command,
    build_stats_command,
    build_unlock_command,
    parse_alert_bits,
)

_LOGGER = logging.getLogger(__name__)

_STATS_DONE = 0x0E
_STATS_POLL_INTERVAL = 0.5  # seconds; a full product request takes 10 to 20 s on an E8
_STATS_MAX_POLLS = 60
_NO_PERCENTAGE = 0xFF

# Set once the machine has initialized its protocol after a connection; the J.O.E. app does
# not read or write before that. Over 76 connections to an E8 it took 8.5 s on average and
# up to 10.5 s. The alerts themselves appear about 1.7 s earlier.
_PROTOCOL_INITIALIZED_BIT = 150
_STATUS_SETTLE_TIME = 20.0
_STATUS_RETRY_INTERVAL = 0.5


def _get_stat_val(data: bytes, offset: int, bytes_per_val: int) -> int:
    """Read a big-endian integer from `data` at `offset * bytes_per_val`."""
    start = offset * bytes_per_val
    if len(data) < start + bytes_per_val:
        return 0
    return int.from_bytes(data[start : start + bytes_per_val], byteorder="big")


class JuraMachine(_JuraConnection):
    """
    Async context manager for a JURA coffee machine over BLE.

    Parameters
    ----------
    address:
        BLE address of the machine (e.g. "AA:BB:CC:DD:EE:FF" on Linux/Windows
        or a UUID string on macOS).
    max_retries:
        Number of reconnection attempts before raising MachineDisconnectedError.
    pin:
        Smart Connect PIN (1 to 4 digits), if one is set on the machine.
    article_number:
        Article number from an earlier scan. Allows connecting when the current
        advertisement has no manufacturer data, e.g. from a passive scanner.
    """

    async def __aenter__(self) -> JuraMachine:
        await self._connect()
        return self

    @classmethod
    def from_ble_device(
        cls,
        ble_device: BLEDevice,
        adv_data: AdvertisementData | None,
        max_retries: int = 3,
        *,
        pin: str | None = None,
        article_number: int | None = None,
    ) -> JuraMachine:
        """
        Create a JuraMachine from a BLEDevice and AdvertisementData.

        Use this in Home Assistant integrations where the Bluetooth subsystem
        provides the device and advertisement data — skips the internal BLE scan.
        `adv_data` may be None or lack manufacturer data if `article_number` is given.
        """
        machine = cls(ble_device.address, max_retries, pin=pin, article_number=article_number)
        machine._ble_device = ble_device
        machine._preset_adv = adv_data
        return machine

    @classmethod
    def parse_advertisement(cls, adv_data: AdvertisementData) -> int:
        """
        Parse a JURA BLE advertisement and return the article number.

        Useful in Home Assistant config flows to identify a discovered device
        and look up its model name via ARTICLE_NAMES.

        Raises MachineNotFoundError if the advertisement data is missing or too short.
        """
        _, article_number = cls._parse_advertisement(adv_data)
        return article_number

    # ------------------------------------------------------------------
    # Identity
    # ------------------------------------------------------------------

    @property
    def address(self) -> str:
        """BLE address of the machine."""
        return self._address

    @property
    def advertisement(self) -> AdvertisementInfo | None:
        """Identity data from the advertisement, or None if it was not received."""
        return self._advertisement

    @property
    def article_number(self) -> int:
        """Article number of the machine. Identifies the exact machine variant."""
        if self._article_number is None:
            raise MachineDisconnectedError("Not connected.")
        return self._article_number

    @property
    def display_name(self) -> str:
        """Customer-facing model name (e.g. 'E8', 'GIGA X8') for this article number."""
        return ARTICLE_NAMES[self.article_number]

    # ------------------------------------------------------------------
    # Status
    # ------------------------------------------------------------------

    async def get_status(self) -> MachineStatus:
        """
        Read MACHINE_STATUS and return a MachineStatus with active alerts.

        The status is decoded with the machine's key and all active alert bits
        are looked up in the machine definition's alert table.

        After connecting, the machine needs about 9 seconds to initialize its protocol
        (bit 150) and reports no real alerts at first. A fresh connection is therefore
        read again until it is done, for up to 20 seconds. If it is still not done, the
        status is returned with initialized=False.
        """
        client, machine_def = self._require_connected()
        loop = asyncio.get_running_loop()
        while True:
            data = await client.read_gatt_char(MACHINE_STATUS_UUID)
            active_bits = parse_alert_bits(bytes(data), self._key)
            _LOGGER.debug("Status %s, alert bits %s", encdec(bytes(data), self._key).hex(), active_bits)
            initialized = _PROTOCOL_INITIALIZED_BIT in active_bits
            connected_at = self._connected_at
            if initialized or connected_at is None or loop.time() - connected_at >= _STATUS_SETTLE_TIME:
                break
            await asyncio.sleep(_STATUS_RETRY_INTERVAL)
        alerts = [a for bit in active_bits if (a := machine_def.alerts.get(bit)) is not None]
        return MachineStatus(alerts=alerts, initialized=initialized)

    async def _get_initialized_status(self) -> MachineStatus:
        """Return the status, or raise if the machine is not ready for requests yet."""
        status = await self.get_status()
        if not status.initialized:
            raise MachineNotReadyError("The machine has not finished starting up its protocol.")
        return status

    async def get_progress(self) -> BrewProgress:
        """
        Read the current brewing state from the PRODUCT_PROGRESS characteristic.

        Returns a BrewProgress with:
          - state: raw state code (0x00=idle, 0x21=heating, 0x24=coffee_ready, 0x3E=enjoy)
          - product_code: active product code (0 when idle)
        """
        client, _ = self._require_connected()
        raw = bytes(await client.read_gatt_char(PRODUCT_PROGRESS_UUID))
        data = encdec(raw, self._key)
        # byte[0] = session key (marker), byte[1] = state, byte[2] = product code
        return BrewProgress(state=data[1], product_code=data[2])

    async def get_about(self) -> MachineInfo:
        """
        Read firmware version strings from the ABOUT_MACHINE characteristic.

        Returns a MachineInfo with:
          - bluefrog_version: BLE module (BlueFrog) firmware version string
          - machine_version: Coffee machine firmware version string
        """
        client, _ = self._require_connected()
        raw = bytes(await client.read_gatt_char(ABOUT_MACHINE_UUID))
        # ABOUT_MACHINE is plaintext - not XOR-encoded like command characteristics

        def _ascii_slice(b: bytes, start: int, end: int) -> str:
            return bytes(x for x in b[start:end] if x != 0).decode("ascii", errors="replace")

        return MachineInfo(
            bluefrog_version=_ascii_slice(raw, 27, 35),
            machine_version=_ascii_slice(raw, 35, 51),
        )

    # ------------------------------------------------------------------
    # Brew
    # ------------------------------------------------------------------

    async def brew(
        self,
        product: Product,
        strength: int | None = None,
        water_ml: int | None = None,
        temperature: Temperature | None = None,
        milk_ml: int | None = None,
        milk_break_ml: int | None = None,
    ) -> None:
        """
        Brew a product.

        Parameters
        ----------
        product:
            The drink to brew.
        strength:
            Strength level (must be in the product's valid values).
        water_ml:
            Water amount in ml (must be within the product's min/max range).
        temperature:
            Brew temperature (must be in the product's valid options).
        milk_ml:
            Milk amount in ml (must be within the product's min/max range).
        milk_break_ml:
            Milk break duration in ml-equivalent (must be within product's range).

        Raises
        ------
        UnsupportedProductError
            If the product is not available on this machine.
        ValueError
            If any option value is out of range or invalid.
        MachineBlockedError
            If the machine has active blocking alerts.
        MachineDisconnectedError
            If not connected.
        """
        client, machine_def = self._require_connected()

        product_def = machine_def.products.get(product)
        if product_def is None:
            raise UnsupportedProductError(f"{product.name} is not available on {machine_def.name}.")

        self._validate_brew_options(product_def, strength, water_ml, temperature, milk_ml, milk_break_ml)

        status = await self._get_initialized_status()
        if not status.is_ready:
            blocking = [a for a in status.alerts if a.blocking]
            raise MachineBlockedError(blocking)

        cmd = build_brew_command(
            product_def,
            self._key,
            strength=strength,
            water_ml=water_ml,
            temperature=temperature,
            milk_ml=milk_ml,
            milk_break_ml=milk_break_ml,
        )
        await client.write_gatt_char(START_PRODUCT_UUID, cmd, response=True)
        _LOGGER.info("Brew command sent: %s", product.name)

    async def cancel_brew(self) -> None:
        """Cancel the currently in-progress brew."""
        client, _ = self._require_connected()
        cmd = build_cancel_brew_command(self._key)
        await client.write_gatt_char(UPDATE_PRODUCT_UUID, cmd, response=True)
        _LOGGER.info("Cancel brew command sent to %s", self._address)

    @staticmethod
    def _validate_brew_options(
        product_def: ProductDefinition,
        strength: int | None,
        water_ml: int | None,
        temperature: Temperature | None,
        milk_ml: int | None,
        milk_break_ml: int | None,
    ) -> None:
        if strength is not None:
            if product_def.strength is None:
                raise ValueError(f"{product_def.name} does not support a strength setting.")
            if strength not in product_def.strength.values:
                raise ValueError(f"Invalid strength {strength}. Valid values: {product_def.strength.values}.")

        if water_ml is not None:
            if product_def.water is None:
                raise ValueError(f"{product_def.name} does not support a water amount setting.")
            r = product_def.water
            if not r.min <= water_ml <= r.max:
                raise ValueError(f"water_ml={water_ml} out of range [{r.min}, {r.max}].")

        if temperature is not None:
            if product_def.temperature is None:
                raise ValueError(f"{product_def.name} does not support a temperature setting.")
            if temperature not in product_def.temperature.options:
                raise ValueError(
                    f"Invalid temperature {temperature}. Valid options: {product_def.temperature.options}."
                )

        if milk_ml is not None:
            if product_def.milk is None:
                raise ValueError(f"{product_def.name} does not support a milk amount setting.")
            r = product_def.milk
            if not r.min <= milk_ml <= r.max:
                raise ValueError(f"milk_ml={milk_ml} out of range [{r.min}, {r.max}].")

        if milk_break_ml is not None:
            if product_def.milk_break is None:
                raise ValueError(f"{product_def.name} does not support a milk break setting.")
            r = product_def.milk_break
            if not r.min <= milk_break_ml <= r.max:
                raise ValueError(f"milk_break_ml={milk_break_ml} out of range [{r.min}, {r.max}].")

    # ------------------------------------------------------------------
    # Statistics
    # ------------------------------------------------------------------

    async def _poll_stats_ready(self, client: BleakClient, mode: StatMode) -> None:
        """
        Poll STATISTICS_COMMAND_UUID until the machine has completely filled the data buffer.

        While it is working, the characteristic echoes the request (byte[0] == key) and the
        data is only partly filled. When done, byte[0] is 0x0E and byte[1] the requested mode.
        Checking the mode avoids accepting the status of an earlier request.
        """
        for _ in range(_STATS_MAX_POLLS):
            await asyncio.sleep(_STATS_POLL_INTERVAL)
            status = encdec(bytes(await client.read_gatt_char(STATISTICS_COMMAND_UUID)), self._key)
            if status[0] == _STATS_DONE and status[1] == mode:
                return
        raise MachineDisconnectedError("Machine did not finish the statistics request in time.")

    async def _get_product_counter_stats(self, mode: StatMode) -> MachineStats:
        """Send a product-counter stats request and return parsed MachineStats."""
        client, machine_def = self._require_connected()

        data = await self._fetch_stat_block(client, mode)

        total_count = _get_stat_val(data, offset=0, bytes_per_val=3)

        product_counts: dict[Product, int] = {}
        for product in machine_def.products:
            code = product.value
            count = _get_stat_val(data, offset=code, bytes_per_val=3)
            if count != 0xFFFF:
                product_counts[product] = count

        return MachineStats(total_count=total_count, product_counts=product_counts)

    async def get_stats(self) -> MachineStats:
        """Read total and per-product brew counts from the machine."""
        return await self._get_product_counter_stats(StatMode.PRODUCT_COUNTERS)

    async def get_daily_stats(self) -> MachineStats:
        """
        Read today's brew counts from the machine.

        Not every machine supports this: an E8 (EF533) answers with its lifetime counts,
        which cannot be told apart from daily counts.
        """
        return await self._get_product_counter_stats(StatMode.DAILY_COUNTERS)

    async def _fetch_stat_block(self, client: BleakClient, mode: StatMode) -> bytes:
        """Send a statistics request and return the decoded data payload."""
        await self._get_initialized_status()
        cmd = build_stats_command(self._key, mode)
        await client.write_gatt_char(STATISTICS_COMMAND_UUID, cmd, response=True)
        await self._poll_stats_ready(client, mode)
        return encdec(bytes(await client.read_gatt_char(STATISTICS_DATA_UUID)), self._key)

    async def get_maintenance(self) -> MaintenanceStats:
        """
        Read maintenance counters and wear percentages from the machine.

        Issues two separate statistics requests:
          - MAINTENANCE_COUNTER (mode=4): 2 bytes/slot, big-endian
          - MAINTENANCE_PERCENT (mode=8): 1 byte/slot

        Returns a MaintenanceStats keyed by the machine's maintenance type names. Percentages
        the machine does not report (0xFF) are omitted.
        """
        client, machine_def = self._require_connected()

        counter_data = await self._fetch_stat_block(client, StatMode.MAINTENANCE_COUNTER)
        counters = {
            name: _get_stat_val(counter_data, offset=i, bytes_per_val=2)
            for i, name in enumerate(machine_def.maintenance_counter_types)
        }

        percent_data = await self._fetch_stat_block(client, StatMode.MAINTENANCE_PERCENT)
        percentages = {
            name: percent
            for i, name in enumerate(machine_def.maintenance_percent_types)
            if (percent := _get_stat_val(percent_data, offset=i, bytes_per_val=1)) != _NO_PERCENTAGE
        }

        return MaintenanceStats(counters=counters, percentages=percentages)

    # ------------------------------------------------------------------
    # Machine control
    # ------------------------------------------------------------------

    async def lock(self) -> None:
        """Lock the machine's touchscreen (Barista mode)."""
        client, _ = self._require_connected()
        await client.write_gatt_char(BARISTA_MODE_UUID, build_lock_command(self._key), response=True)

    async def unlock(self) -> None:
        """Unlock the machine's touchscreen (Barista mode)."""
        client, _ = self._require_connected()
        await client.write_gatt_char(BARISTA_MODE_UUID, build_unlock_command(self._key), response=True)

    async def shutdown(self) -> None:
        """Send the machine shutdown command."""
        client, _ = self._require_connected()
        await client.write_gatt_char(P_MODE_UUID, build_shutdown_command(self._key), response=True)
        _LOGGER.info("Shutdown command sent to %s", self._address)
