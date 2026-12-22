"""Tests for py-jura data models."""

import pytest

from py_jura.models import Alert, BrewProgress, MachineStatus


class TestAlert:
    def test_blocking(self):
        a = Alert(bit=1, key="fill_water", blocking=True)
        assert a.blocking is True

    def test_non_blocking(self):
        a = Alert(bit=12, key="heating_up", blocking=False)
        assert a.blocking is False

    def test_frozen(self):
        a = Alert(bit=1, key="fill_water", blocking=True)
        with pytest.raises(Exception):
            a.key = "other"  # type: ignore[misc]


class TestMachineStatus:
    def test_ready_when_no_alerts(self):
        assert MachineStatus(alerts=[]).is_ready is True

    def test_ready_when_only_non_blocking_alerts(self):
        alerts = [Alert(bit=12, key="heating_up", blocking=False)]
        assert MachineStatus(alerts=alerts).is_ready is True

    def test_not_ready_when_blocking_alert(self):
        alerts = [Alert(bit=1, key="fill_water", blocking=True)]
        assert MachineStatus(alerts=alerts).is_ready is False

    def test_not_ready_when_mixed_alerts(self):
        alerts = [
            Alert(bit=12, key="heating_up", blocking=False),
            Alert(bit=1, key="fill_water", blocking=True),
        ]
        assert MachineStatus(alerts=alerts).is_ready is False

    def test_frozen(self):
        status = MachineStatus(alerts=[])
        with pytest.raises(Exception):
            status.alerts = []  # type: ignore[misc]


class TestProductPreparationStates:
    """State codes from the J.O.E. app; only the plain coffee ones were known before."""

    @pytest.mark.parametrize(
        "state",
        [0x21, 0x31, 0x32, 0x33, 0x34, 0x37, 0x38, 0x39, 0x3C, 0x3D, 0x40, 0x41, 0x42, 0x43, 0x44, 0x45, 0x46],
    )
    def test_preparing_a_drink_is_not_idle(self, state):
        progress = BrewProgress(state=state, product_code=4)
        assert progress.is_idle is False
        assert progress.is_done is False
        assert not progress.description.startswith("Unknown")

    @pytest.mark.parametrize("state", [0x00, 0x2A])
    def test_idle(self, state):
        assert BrewProgress(state=state, product_code=0).is_idle is True
