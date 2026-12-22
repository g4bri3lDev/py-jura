"""
BLE connection lifecycle for JuraMachine.

This module is internal - import JuraMachine from py_jura.machine instead.
"""

from __future__ import annotations

import asyncio
import logging

from bleak import BleakClient, BleakScanner
from bleak.backends.device import BLEDevice
from bleak.backends.scanner import AdvertisementData
from bleak.exc import BleakError
from bleak_retry_connector import establish_connection

from py_jura.exceptions import InvalidPinError, MachineDisconnectedError, MachineNotFoundError
from py_jura.machines import MACHINES, MachineDefinition
from py_jura.models import AdvertisementInfo
from py_jura.protocol import (
    DEFAULT_KEY,
    P_MODE_UUID,
    build_disconnect_command,
    build_heartbeat_command,
    build_pin_command,
    parse_manufacturer_data,
)

_LOGGER = logging.getLogger(__name__)
_HEARTBEAT_INTERVAL = 9  # seconds between heartbeat write to P_MODE

# Seconds. Without these, leaving a machine that was switched off waits for the limits of
# the Bluetooth stack, which can add up to more than a minute.
_GOODBYE_TIMEOUT = 3
_DISCONNECT_TIMEOUT = 10


class _JuraConnection:  # pylint: disable=too-many-instance-attributes
    """
    BLE connection lifecycle mixin for JuraMachine.

    Handles scanning, connecting, heartbeating, and reconnecting.
    All states are stored on `self` and shared with the JuraMachine subclass.
    """

    def __init__(
        self,
        address: str,
        max_retries: int = 3,
        *,
        pin: str | None = None,
        article_number: int | None = None,
    ) -> None:
        if pin is not None:
            build_pin_command(DEFAULT_KEY, pin)  # raises ValueError if malformed
        self._address = address
        self._max_retries = max_retries

        self._pin = pin
        self._known_article_number = article_number
        self._advertisement: AdvertisementInfo | None = None

        self._key: int = DEFAULT_KEY
        self._article_number: int | None = None
        self._machine_def: MachineDefinition | None = None
        self._client: BleakClient | None = None
        self._ble_device: BLEDevice | None = None
        self._preset_adv: AdvertisementData | None = None

        self._heartbeat_task: asyncio.Task[None] | None = None
        self._connected_at: float | None = None
        self._stop_heartbeat = asyncio.Event()
        self._disconnecting = False

    # ------------------------------------------------------------------
    # Context manager
    # ------------------------------------------------------------------

    async def __aenter__(self) -> _JuraConnection:
        await self._connect()
        return self

    async def __aexit__(self, exc_type: object, exc: object, tb: object) -> None:
        await self._disconnect()

    # ------------------------------------------------------------------
    # Connection lifecycle
    # ------------------------------------------------------------------

    async def _connect(self) -> None:
        """Scan for the device, parse advertisement, establish BLE connection."""
        adv: AdvertisementData | None
        if self._ble_device is not None:
            device, adv = self._ble_device, self._preset_adv
        else:
            _LOGGER.debug("Scanning for JURA machine at %s", self._address)
            device, adv = await self._scan()
            self._ble_device = device

        article_number = self._identify(adv)

        machine_def = MACHINES.get(article_number)
        if machine_def is None:
            raise MachineNotFoundError(
                f"Unknown article number {article_number} (address: {self._address}). "
                "The machine model is not supported."
            )
        self._machine_def = machine_def
        _LOGGER.debug(
            "Identified %s (article %d), key=0x%02X",
            machine_def.name,
            article_number,
            self._key,
        )

        self._client = await self._open_client(device)
        self._connected_at = asyncio.get_running_loop().time()
        _LOGGER.debug("Connected to %s", self._address)

        self._stop_heartbeat.clear()
        self._heartbeat_task = asyncio.create_task(self._heartbeat_run())

    def _identify(self, adv: AdvertisementData | None) -> int:
        """
        Set key and article number, preferring advertised values over the known article number.

        Returns the article number.
        """
        info = parse_manufacturer_data(adv.manufacturer_data) if adv is not None else None
        self._advertisement = info
        if info is not None:
            if info.pin_required and self._pin is None:
                raise InvalidPinError(f"The machine at {self._address} requires a PIN.")
            self._key, self._article_number = info.key, info.article_number
            return info.article_number

        if self._known_article_number is None:
            raise MachineNotFoundError(
                "JURA manufacturer data missing or too short - could not identify the machine. "
                "It is only sent to active scanners; pass article_number to connect without it."
            )
        self._key, self._article_number = DEFAULT_KEY, self._known_article_number
        return self._known_article_number

    async def _open_client(self, device: BLEDevice) -> BleakClient:
        """Establish the BLE connection and authorize with the PIN, if one is set."""
        client = await establish_connection(
            BleakClient,
            device,
            device.name or self._address,
            disconnected_callback=self._on_disconnect,
        )
        if self._pin is None:
            return client
        try:
            await client.write_gatt_char(P_MODE_UUID, build_pin_command(self._key, self._pin), response=True)
        except BleakError as exc:
            rejected = client.is_connected
            await self._close(client)
            if rejected:
                raise InvalidPinError(f"The machine at {self._address} rejected the PIN.") from exc
            raise MachineDisconnectedError(f"Lost {self._address} while sending the PIN.") from exc
        except BaseException:
            # A timeout or cancellation: nobody else knows this client yet
            await self._close(client)
            raise
        return client

    async def _disconnect(self) -> None:
        """Send a graceful disconnect command, stop heartbeat, close BLE."""
        self._disconnecting = True

        if self._heartbeat_task is not None:
            self._stop_heartbeat.set()
            self._heartbeat_task.cancel()
            try:
                await self._heartbeat_task
            except asyncio.CancelledError:
                pass
            self._heartbeat_task = None

        if self._client and self._client.is_connected:
            try:
                async with asyncio.timeout(_GOODBYE_TIMEOUT):
                    cmd = build_disconnect_command(self._key)
                    await self._client.write_gatt_char(P_MODE_UUID, cmd, response=False)
            except Exception:
                pass  # best-effort; proceed with BLE disconnect regardless
            await self._close(self._client)

        self._disconnecting = False

    async def _close(self, client: BleakClient) -> None:
        """Close the BLE connection without waiting long for a machine that has vanished."""
        try:
            async with asyncio.timeout(_DISCONNECT_TIMEOUT):
                await client.disconnect()
            _LOGGER.debug("Disconnected from %s", self._address)
        except (BleakError, TimeoutError) as exc:
            _LOGGER.debug("Could not disconnect cleanly from %s: %r", self._address, exc)

    def _on_disconnect(self, _client: BleakClient) -> None:
        """Called by bleak on unexpected disconnection."""
        if not self._disconnecting:
            _LOGGER.warning("Unexpected disconnection from %s", self._address)
            self._stop_heartbeat.set()

    # ------------------------------------------------------------------
    # Scanning and advertisement parsing
    # ------------------------------------------------------------------

    async def _scan(self) -> tuple[BLEDevice, AdvertisementData]:
        """
        Scan BLE and return (BLEDevice, AdvertisementData) for our address.

        The first packets can lack the manufacturer data (it comes in the scan response),
        so keep scanning for it unless the article number is already known.
        """
        found: tuple[BLEDevice, AdvertisementData] | None = None
        seen_without_data = False
        target = self._address.upper()

        def callback(device: BLEDevice, adv: AdvertisementData) -> None:
            nonlocal found, seen_without_data
            if device.address.upper() != target:
                return
            if self._known_article_number is not None or parse_manufacturer_data(adv.manufacturer_data):
                found = (device, adv)
            else:
                seen_without_data = True

        async with BleakScanner(detection_callback=callback):
            for _ in range(100):
                if found:
                    break
                await asyncio.sleep(0.1)

        if not found and seen_without_data:
            raise MachineNotFoundError(
                f"JURA machine at {self._address} was seen, but sent no manufacturer data. "
                "An active scan is needed, or pass article_number to connect without it."
            )
        if not found:
            raise MachineNotFoundError(f"JURA machine not found at {self._address} after 10 seconds of scanning.")

        return found

    @staticmethod
    def _parse_advertisement(adv: AdvertisementData) -> tuple[int, int]:
        """
        Extract key and article number from BLE manufacturer data.

        Returns (key, article_number).
        """
        info = parse_manufacturer_data(adv.manufacturer_data)
        if info is not None:
            return info.key, info.article_number

        raise MachineNotFoundError(
            "JURA advertisement data missing or too short - could not extract encryption key and article number."
        )

    # ------------------------------------------------------------------
    # Heartbeat + reconnection
    # ------------------------------------------------------------------

    async def _heartbeat_run(self) -> None:
        """Send a heartbeat every 9 s to stay in BLE mode. Reconnects on a drop."""
        while True:
            try:
                await asyncio.wait_for(self._stop_heartbeat.wait(), timeout=_HEARTBEAT_INTERVAL)
            except asyncio.TimeoutError:
                pass  # normal; send heartbeat

            if self._stop_heartbeat.is_set() and self._disconnecting:
                return  # clean shutdown requested

            if self._stop_heartbeat.is_set():
                self._stop_heartbeat.clear()
                try:
                    await self._reconnect_with_backoff()
                except MachineDisconnectedError:
                    _LOGGER.error("Failed to reconnect to %s", self._address)
                    return
                continue

            if self._client and self._client.is_connected:
                try:
                    cmd = build_heartbeat_command(self._key)
                    await self._client.write_gatt_char(P_MODE_UUID, cmd, response=False)
                    _LOGGER.debug("Heartbeat sent to %s", self._address)
                except Exception as exc:
                    _LOGGER.warning("Heartbeat failed: %s", exc)

    async def _reconnect_with_backoff(self) -> None:
        """Reconnect with exponential backoff up to max_retries."""
        assert self._ble_device is not None

        for attempt in range(self._max_retries):
            delay = 2**attempt
            _LOGGER.info(
                "Reconnect attempt %d/%d in %ds…",
                attempt + 1,
                self._max_retries,
                delay,
            )
            await asyncio.sleep(delay)
            try:
                self._client = await self._open_client(self._ble_device)
                self._connected_at = asyncio.get_running_loop().time()
                _LOGGER.info("Reconnected to %s", self._address)
                return
            except Exception as exc:
                _LOGGER.warning("Reconnect attempt %d failed: %s", attempt + 1, exc)

        raise MachineDisconnectedError(f"Failed to reconnect to {self._address} after {self._max_retries} attempts.")

    # ------------------------------------------------------------------
    # Guard
    # ------------------------------------------------------------------

    def _require_connected(self) -> tuple[BleakClient, MachineDefinition]:
        """Return (client, machine_def), raising MachineDisconnectedError if not connected."""
        if self._client is None or not self._client.is_connected:
            raise MachineDisconnectedError(
                f"Not connected to {self._address}. Use 'async with JuraMachine(...)' first."
            )
        if self._machine_def is None:
            raise MachineDisconnectedError("Machine definition not loaded.")
        return self._client, self._machine_def
