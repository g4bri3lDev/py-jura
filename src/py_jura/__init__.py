"""py-jura - Python library for controlling JURA coffee machines over Bluetooth."""

from py_jura.exceptions import (
    InvalidPinError,
    JuraError,
    MachineBlockedError,
    MachineDisconnectedError,
    MachineNotFoundError,
    MachineNotReadyError,
    UnsupportedProductError,
)
from py_jura.machine import JuraMachine
from py_jura.machines import ARTICLE_NAMES
from py_jura.models import (
    AdvertisementInfo,
    Alert,
    BrewProgress,
    MachineInfo,
    MachineStats,
    MachineStatus,
    MaintenanceStats,
)
from py_jura.products import Product, Temperature
from py_jura.protocol import JURA_MANUFACTURER_ID, JURA_PIN_MANUFACTURER_ID, parse_manufacturer_data

__version__ = "0.3.1"

__all__ = [
    "JuraMachine",
    "ARTICLE_NAMES",
    "JURA_MANUFACTURER_ID",
    "JURA_PIN_MANUFACTURER_ID",
    "parse_manufacturer_data",
    "AdvertisementInfo",
    "Product",
    "Temperature",
    "MachineStatus",
    "MachineStats",
    "MachineInfo",
    "MaintenanceStats",
    "BrewProgress",
    "Alert",
    "InvalidPinError",
    "JuraError",
    "MachineBlockedError",
    "MachineDisconnectedError",
    "MachineNotFoundError",
    "MachineNotReadyError",
    "UnsupportedProductError",
]
