"""
Machine definition for JURA W8 (EB) - EF1096V2.

Alerts and maintenance slots are assumed to match EF1096: J.O.E. 5 does not list them per family.
"""

from __future__ import annotations

from py_jura.machines.ef1096 import ALERTS, MAINTENANCE_COUNTER_TYPES, MAINTENANCE_PERCENT_TYPES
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
    15765,
    15766,
    15786,
    15787,
    15788,
    15800,
    15801,
)

ARTICLE_NAMES: dict[int, str] = {
    15765: "W8 (EB)",
    15766: "W8 (SB)",
    15786: "W8 (INTB)",
    15787: "W8 (CNB)",
    15788: "W8 (NAB)",
    15800: "W8 (CUSTB)",
    15801: "W8 (KRBS)",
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
    Product.CAPPUCCINO: ProductDefinition(
        product=Product.CAPPUCCINO,
        name="Cappuccino",
        strength=StrengthOption(arg=3, values=(1, 2, 3, 4, 5, 6, 7, 8, 9, 10), default=8),
        water=RangeOption(arg=4, min=25, max=240, step=5, default=60),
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
    Product.ESPRESSO_MACCHIATO: ProductDefinition(
        product=Product.ESPRESSO_MACCHIATO,
        name="Espresso Macchiato",
        strength=StrengthOption(arg=3, values=(1, 2, 3, 4, 5, 6, 7, 8, 9, 10), default=8),
        water=RangeOption(arg=4, min=15, max=80, step=5, default=25),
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
    Product.LATTE_MACCHIATO: ProductDefinition(
        product=Product.LATTE_MACCHIATO,
        name="Latte Macchiato",
        strength=StrengthOption(arg=3, values=(1, 2, 3, 4, 5, 6, 7, 8, 9, 10), default=8),
        water=RangeOption(arg=4, min=25, max=240, step=5, default=45),
        temperature=TemperatureOption(
            arg=7,
            options=(
                Temperature.LOW,
                Temperature.NORMAL,
                Temperature.HIGH,
            ),
            default=Temperature.HIGH,
        ),
        milk_break=RangeOption(arg=11, min=0, max=60, step=1, default=30),
    ),
    Product.MILK_FOAM: ProductDefinition(product=Product.MILK_FOAM, name="Milk Foam"),
    Product.HOT_WATER: ProductDefinition(
        product=Product.HOT_WATER,
        name="Hotwater Portion",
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
    Product.TWO_ESPRESSI_ENA: ProductDefinition(
        product=Product.TWO_ESPRESSI_ENA,
        name="2 Espressi",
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
    Product.TWO_COFFEES_ENA: ProductDefinition(
        product=Product.TWO_COFFEES_ENA,
        name="2 Coffee",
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
        strength=StrengthOption(arg=3, values=(1, 2, 3, 4, 5, 6, 7, 8, 9, 10), default=5),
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
    Product.FLAT_WHITE: ProductDefinition(
        product=Product.FLAT_WHITE,
        name="1 Flat White",
        strength=StrengthOption(arg=3, values=(1, 2, 3, 4, 5, 6, 7, 8, 9, 10), default=5),
        water=RangeOption(arg=4, min=25, max=240, step=5, default=60),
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
    Product.CORTADO: ProductDefinition(
        product=Product.CORTADO,
        name="Cortado",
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
}
