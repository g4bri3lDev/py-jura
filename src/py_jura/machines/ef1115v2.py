"""
Machine definition for JURA W4 (EB) - EF1115V2.

Alerts and maintenance slots are assumed to match EF1115: J.O.E. 5 does not list them per family.
"""

from __future__ import annotations

from py_jura.machines.ef1115 import ALERTS, MAINTENANCE_COUNTER_TYPES, MAINTENANCE_PERCENT_TYPES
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
    15778,
    15779,
    15791,
    15803,
)

ARTICLE_NAMES: dict[int, str] = {
    15778: "W4 (EB)",
    15779: "W4 (SB)",
    15791: "W4 (KRBS)",
    15803: "W4 (CNB)",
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
    Product.CAFE_BARISTA: ProductDefinition(
        product=Product.CAFE_BARISTA,
        name="Cafe Barista / Americano",
        strength=StrengthOption(arg=3, values=(1, 2, 3, 4, 5, 6, 7, 8, 9, 10), default=6),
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
        water=RangeOption(arg=4, min=25, max=240, step=5, default=240),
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
    Product.ESPRESSO_DOPPIO: ProductDefinition(
        product=Product.ESPRESSO_DOPPIO,
        name="Espresso Doppio",
        strength=StrengthOption(arg=3, values=(1, 2, 3, 4, 5, 6, 7, 8, 9, 10), default=6),
        water=RangeOption(arg=4, min=30, max=160, step=5, default=90),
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
    Product.TWO_ESPRESSI_ENA: ProductDefinition(product=Product.TWO_ESPRESSI_ENA, name="2 Espressi"),
    Product.TWO_COFFEES_ENA: ProductDefinition(product=Product.TWO_COFFEES_ENA, name="2 Coffee"),
}
