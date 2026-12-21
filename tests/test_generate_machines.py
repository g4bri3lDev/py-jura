"""Tests for scripts/generate_machines.py."""

from __future__ import annotations

import importlib.util
import json
from pathlib import Path

import pytest

_SCRIPT = Path(__file__).parent.parent / "scripts" / "generate_machines.py"


@pytest.fixture(scope="module")
def gen():
    spec = importlib.util.spec_from_file_location("generate_machines", _SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _entry(model: str, ef: str) -> list[dict]:
    return [{"model": model, "ef": ef, "group": 5, "softwareVersion": "default"}]


_ESPRESSO = {
    "name": "Espresso",
    "code": "02",
    "coffeeStrength": [{"value": v} for v in (1, 2, 1, 2, 3)],
    "defaultCoffeeStrength": 2,
    "waterAmount": {"min": "15", "max": "80", "step": "5"},
    "defaultWaterAmount": "45",
    "temperature": [{"value": 1}, {"value": 2}],
    "defaultTemperature": 2,
}
_LATTE = {
    "name": " Latte Macchiato",
    "code": "07",
    "milkAmount": {"min": "0", "max": "120", "step": "1"},
    "defaultMilkAmount": "22",
    "milkBreak": {"min": "0", "max": "60", "step": "1"},
    "defaultMilkBreak": "30",
}
_POWDER = {"name": "Powderproduct", "code": "0F"}


class TestLoadArticles:
    def test_groups_by_family_and_skips_demo_and_test_entries(self, gen):
        machines = {
            "1": _entry("E8 (EB)", "EF533"),
            "2": _entry("DEMO EF533", "EF533"),
            "3": _entry("Test EF533", "EF533"),
            "4": _entry("DEMO EF1142 PP3", "EF1142"),
        }
        assert gen.load_articles({"machines": machines}) == {"ef533": {1: "E8 (EB)"}}


class TestUpdateArticles:
    def test_replaces_only_the_article_tables(self, gen):
        old = (
            '"""Doc."""\n\nARTICLE_NUMBERS: tuple[int, ...] = (\n    1,\n    2,\n)\n\n'
            'ARTICLE_NAMES: dict[int, str] = {\n    1: "A (x)",\n    2: "B",\n}\n\nPRODUCTS = {"keep": 1}\n'
        )
        ns: dict = {}
        new = gen.update_articles(old, {3: 'C "3"', 1: "A"})
        exec(new, ns)
        assert ns["ARTICLE_NUMBERS"] == (1, 3)
        assert ns["ARTICLE_NAMES"] == {1: "A", 3: 'C "3"'}
        assert new.endswith('PRODUCTS = {"keep": 1}\n')

    @pytest.mark.parametrize(
        ("numbers", "names"),
        [("(5,)", '{5: "A (x)"}'), ("()", "{}")],
        ids=["single article", "no articles"],
    )
    def test_handles_tables_collapsed_by_the_formatter(self, gen, numbers, names):
        old = f"ARTICLE_NUMBERS: tuple[int, ...] = {numbers}\n\nARTICLE_NAMES: dict[int, str] = {names}\n\nX = (1,)\n"
        ns: dict = {}
        exec(gen.update_articles(old, {6: "B"}), ns)
        assert (ns["ARTICLE_NUMBERS"], ns["ARTICLE_NAMES"], ns["X"]) == ((6,), {6: "B"}, (1,))

    def test_fails_if_tables_are_missing(self, gen):
        with pytest.raises(ValueError):
            gen.update_articles("PRODUCTS = {}\n", {1: "A"})


class TestRenderFamily:
    @pytest.fixture
    def module(self, gen):
        ns: dict = {}
        source = gen.render_family("ef9999", {7: "X1"}, {"products": [_ESPRESSO, _LATTE, _POWDER]}, "ef1096")
        exec(source, ns)
        return ns

    def test_products(self, module):
        from py_jura.products import Product, Temperature

        products = module["PRODUCTS"]
        assert set(products) == {Product.ESPRESSO, Product.LATTE_MACCHIATO}  # unknown codes are skipped
        espresso = products[Product.ESPRESSO]
        assert (espresso.strength.arg, espresso.strength.values, espresso.strength.default) == (3, (1, 2, 3), 2)
        assert (espresso.water.arg, espresso.water.min, espresso.water.max, espresso.water.default) == (4, 15, 80, 45)
        assert espresso.temperature.arg == 7
        assert espresso.temperature.default is Temperature.HIGH
        latte = products[Product.LATTE_MACCHIATO]
        assert latte.name == "Latte Macchiato"
        assert (latte.milk.arg, latte.milk.min, latte.milk.default) == (5, 0, 22)
        assert (latte.milk_break.arg, latte.milk_break.default) == (11, 30)
        assert latte.strength is None

    def test_alerts_and_maintenance_come_from_template(self, module):
        from py_jura.machines import ef1096

        assert module["ALERTS"] is ef1096.ALERTS
        assert module["MAINTENANCE_COUNTER_TYPES"] is ef1096.MAINTENANCE_COUNTER_TYPES


class TestGenerate:
    def test_updates_existing_and_creates_new_families(self, gen, tmp_path):
        config = tmp_path / "config"
        out = tmp_path / "out"
        config.mkdir()
        out.mkdir()
        machines = {"1": _entry("Old", "EF_A"), "2": _entry("New", "EF1105V2")}
        (config / "machines.json").write_text(json.dumps({"machines": machines}))
        (config / "EF1105V2.json").write_text(json.dumps({"products": [_ESPRESSO]}))
        (out / "ef_a.py").write_text(
            "ARTICLE_NUMBERS: tuple[int, ...] = (\n    9,\n)\n\nARTICLE_NAMES: dict[int, str] = {\n    9: 'x',\n}\n"
        )
        (out / "ef1105.py").write_text(
            "ARTICLE_NUMBERS: tuple[int, ...] = (\n    2,\n)\n\nARTICLE_NAMES: dict[int, str] = {\n    2: 'x',\n}\n"
        )
        gen.generate(config, out)
        ns: dict = {}
        exec((out / "ef_a.py").read_text(), ns)
        # Article 9 is not in the new list (e.g. relabelled as a demo unit): support must not be dropped
        assert ns["ARTICLE_NAMES"] == {1: "Old", 9: "x"}
        # A V2 family takes its alerts and maintenance slots from the family it replaces
        assert "from py_jura.machines.ef1105 import" in (out / "ef1105v2.py").read_text()
        # An article that moved away must not stay registered twice
        ns = {}
        exec((out / "ef1105.py").read_text(), ns)
        assert ns["ARTICLE_NUMBERS"] == ()
