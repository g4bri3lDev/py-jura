"""Data models for py-jura."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date

from py_jura.products import Product


@dataclass(frozen=True)
class Alert:
    """A machine alert decoded from the MACHINE_STATUS characteristic."""

    bit: int
    key: str  # snake_case identifier e.g. "fill_water"
    blocking: bool  # True = machine will not brew until resolved


@dataclass(frozen=True)
class MachineStatus:
    """Current status snapshot of the coffee machine."""

    alerts: list[Alert]
    # False until the machine sets its "protocol initialized" bit; the alerts mean nothing before
    initialized: bool = True

    @property
    def is_ready(self) -> bool:
        """True when no blocking alerts are active."""
        return not any(a.blocking for a in self.alerts)


@dataclass(frozen=True)
class MachineStats:
    """
    Product brew counts read from the STATISTICS_DATA characteristic.

    Attributes
    ----------
    total_count:
        Total number of products brewed across all types (slot 0 in the data).
    product_counts:
        Maps each Product enum member to its individual brew count.
        Products with no recorded brews are omitted.
    """

    total_count: int
    product_counts: dict[Product, int] = field(default_factory=dict)


@dataclass(frozen=True)
class AdvertisementInfo:  # pylint: disable=too-many-instance-attributes
    """
    Identity data from the machine's BLE manufacturer data.

    This data arrives in the scan response, so it is only visible to active scanners.
    It holds no alerts, brew progress or counters. Fields after `pin_required` are
    None when the advertisement is too short to contain them.

    `feature_flags` is the raw flag byte: its bit meanings differ between versions of
    the JURA app, and it stayed at 0 on the tested E8.
    """

    key: int
    article_number: int
    pin_required: bool
    bluefrog_version: str
    bootloader_version: int
    machine_number: int | None = None
    serial_number: int | None = None
    production_date: date | None = None
    secondary_production_date: date | None = None
    tablet_protocol_level: int | None = None
    feature_flags: int | None = None


@dataclass(frozen=True)
class MachineInfo:
    """Firmware version strings from the ABOUT_MACHINE characteristic."""

    bluefrog_version: str  # BlueFrog (BLE module) firmware version
    machine_version: str  # Coffee machine firmware version


@dataclass(frozen=True)
class MaintenanceStats:
    """
    Maintenance counters and wear percentages from the STATISTICS characteristics.

    Both dicts are keyed by maintenance type name (e.g. "cleaning", "decalc").
    Type names and their order are defined in the machine's MachineDefinition.
    """

    counters: dict[str, int]  # number of times each maintenance was performed
    percentages: dict[str, int]  # remaining capacity 0–100; 0 = service overdue, 100 = just serviced


# State codes the machine reports while it prepares a drink, as listed in the J.O.E. app.
_PREPARING_STATES: frozenset[int] = frozenset(
    {
        *(0x21, 0x39, 0x3C, 0x3D),  # heating up, coffee
        *(0x31, 0x32, 0x33, 0x34, 0x37, 0x38),  # drinks with milk or milk foam
        *(0x40, 0x41, 0x42, 0x43),  # hot water, steam
        *(0x44, 0x45, 0x46),  # coffee together with bypass water, milk or milk foam
    }
)

# Any other value (including 0x00 = true idle) is treated as idle.
_BREW_ACTIVE_STATES: frozenset[int] = _PREPARING_STATES | {0x0E, 0x24, 0x25, 0x3E}


@dataclass(frozen=True)
class BrewProgress:
    """
    Real-time brewing state from the PRODUCT_PROGRESS characteristic.

    Attributes
    ----------
    state:
        Raw state code from decoded byte[1].  Confirmed values on EF533:
        0x00=idle, 0x39=brew_starting, 0x3C=dispensing, 0x3E=enjoy/done
    product_code:
        Raw product code from decoded byte[2].  0 when no product is active.
    """

    state: int
    product_code: int

    @property
    def description(self) -> str:
        """Human-readable description of the current state."""
        labels: dict[int, str] = {
            0x00: "Idle",
            0x39: "Starting",
            0x3C: "Brewing",
            0x3E: "Done",
        }
        if self.state in _PREPARING_STATES and self.state not in labels:
            return "Heating" if self.state == 0x21 else "Brewing"
        return labels.get(self.state, f"Unknown (0x{self.state:02X})")

    @property
    def is_idle(self) -> bool:
        """True when the machine has no active brew or alert process."""
        return self.state not in _BREW_ACTIVE_STATES

    @property
    def is_done(self) -> bool:
        """True when the product is ready or in the cup (Coffee Ready or Enjoy)."""
        return self.state in (0x24, 0x3E)

    @property
    def product(self) -> Product | None:
        """The active Product enum member, or None if the code is unrecognised."""
        try:
            return Product(self.product_code)
        except ValueError:
            return None
