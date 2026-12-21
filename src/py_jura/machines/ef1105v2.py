"""
Machine definition for JURA X4 (SB) - EF1105V2.

Alerts and maintenance slots are assumed to match EF1105: J.O.E. 5 does not list them per family.
"""

from __future__ import annotations

from py_jura.machines.ef1105 import ALERTS, MAINTENANCE_COUNTER_TYPES, MAINTENANCE_PERCENT_TYPES
from py_jura.products import Product, ProductDefinition, RangeOption, StrengthOption, Temperature, TemperatureOption

__all__ = [
    "ALERTS",
    "ARTICLE_NAMES",
    "ARTICLE_NUMBERS",
    "MAINTENANCE_COUNTER_TYPES",
    "MAINTENANCE_PERCENT_TYPES",
    "PRODUCTS",
]

ARTICLE_NUMBERS: tuple[int, ...] = (
    15761,
    15762,
    15785,
)

ARTICLE_NAMES: dict[int, str] = {
    15761: "X4 (SB)",
    15762: "X4 (EB)",
    15785: "X4 (KRBS)",
}

PRODUCTS: dict[Product, ProductDefinition] = {
    Product.ESPRESSO: ProductDefinition(
        product=Product.ESPRESSO,
        name="Espresso",
        strength=StrengthOption(arg=3, values=(1, 2, 3, 4, 5, 6, 7, 8, 9, 10), default=8),
        water=RangeOption(arg=4, min=15, max=80, step=5, default=45),
        temperature=TemperatureOption(
            arg=7,
            options=(
                Temperature.LOW,
                Temperature.NORMAL,
                Temperature.HIGH,
            ),
            default=Temperature.HIGH,
        ),
    ),
    Product.COFFEE: ProductDefinition(
        product=Product.COFFEE,
        name="Coffee",
        strength=StrengthOption(arg=3, values=(1, 2, 3, 4, 5, 6, 7, 8, 9, 10), default=5),
        water=RangeOption(arg=4, min=25, max=240, step=5, default=100),
        temperature=TemperatureOption(
            arg=7,
            options=(
                Temperature.LOW,
                Temperature.NORMAL,
                Temperature.HIGH,
            ),
            default=Temperature.NORMAL,
        ),
    ),
    Product.CAFE_BARISTA: ProductDefinition(
        product=Product.CAFE_BARISTA,
        name="Cafe Barista / Americano",
        strength=StrengthOption(arg=3, values=(1, 2, 3, 4, 5, 6, 7, 8, 9, 10), default=7),
        water=RangeOption(arg=4, min=25, max=240, step=5, default=70),
        temperature=TemperatureOption(
            arg=7,
            options=(
                Temperature.LOW,
                Temperature.NORMAL,
                Temperature.HIGH,
            ),
            default=Temperature.NORMAL,
        ),
    ),
    Product.AMERICANO: ProductDefinition(
        product=Product.AMERICANO,
        name="Barista Lungo",
        strength=StrengthOption(arg=3, values=(1, 2, 3, 4, 5, 6, 7, 8, 9, 10), default=7),
        water=RangeOption(arg=4, min=25, max=240, step=5, default=120),
        temperature=TemperatureOption(
            arg=7,
            options=(
                Temperature.LOW,
                Temperature.NORMAL,
                Temperature.HIGH,
            ),
            default=Temperature.NORMAL,
        ),
    ),
    Product.HOT_WATER: ProductDefinition(
        product=Product.HOT_WATER,
        name="Hotwater Portion(normal)",
        water=RangeOption(arg=4, min=25, max=300, step=5, default=220),
        temperature=TemperatureOption(
            arg=7,
            options=(
                Temperature.LOW,
                Temperature.NORMAL,
                Temperature.HIGH,
            ),
            default=Temperature.NORMAL,
        ),
    ),
    Product.HOT_WATER_GREEN_TEA: ProductDefinition(
        product=Product.HOT_WATER_GREEN_TEA,
        name="Hotwater Portion(Green tea)",
        water=RangeOption(arg=4, min=25, max=300, step=5, default=220),
        temperature=TemperatureOption(
            arg=7,
            options=(
                Temperature.LOW,
                Temperature.NORMAL,
                Temperature.HIGH,
            ),
            default=Temperature.LOW,
        ),
    ),
    Product.LUNGO_BARISTA: ProductDefinition(
        product=Product.LUNGO_BARISTA,
        name="Coffee Special",
        strength=StrengthOption(arg=3, values=(1, 2, 3, 4, 5, 6, 7, 8, 9, 10), default=6),
        water=RangeOption(arg=4, min=25, max=240, step=5, default=200),
        temperature=TemperatureOption(
            arg=7,
            options=(
                Temperature.LOW,
                Temperature.NORMAL,
                Temperature.HIGH,
            ),
            default=Temperature.NORMAL,
        ),
    ),
    Product.POT: ProductDefinition(
        product=Product.POT,
        name="Pot",
        strength=StrengthOption(arg=3, values=(1, 2, 3, 4, 5, 6, 7, 8, 9, 10), default=5),
        water=RangeOption(arg=4, min=25, max=240, step=5, default=100),
        temperature=TemperatureOption(
            arg=7,
            options=(
                Temperature.LOW,
                Temperature.NORMAL,
                Temperature.HIGH,
            ),
            default=Temperature.HIGH,
        ),
    ),
    Product.TWO_ESPRESSI_ENA: ProductDefinition(product=Product.TWO_ESPRESSI_ENA, name="2x Espresso"),
    Product.TWO_COFFEES_ENA: ProductDefinition(product=Product.TWO_COFFEES_ENA, name="2x Coffee"),
    Product.TWO_CAFE_BARISTAS: ProductDefinition(product=Product.TWO_CAFE_BARISTAS, name="2x Americano"),
    Product.TWO_LUNGOS: ProductDefinition(product=Product.TWO_LUNGOS, name="2x Lungo"),
}
