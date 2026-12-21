"""
Machine definition for JURA X10 (SB) - EF1100V2.

Alerts and maintenance slots are assumed to match EF1100: J.O.E. 5 does not list them per family.
"""

from __future__ import annotations

from py_jura.machines.ef1100 import ALERTS, MAINTENANCE_COUNTER_TYPES, MAINTENANCE_PERCENT_TYPES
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
    15763,
    15764,
    15781,
    15782,
    15783,
    15784,
    15797,
    15798,
    15799,
)

ARTICLE_NAMES: dict[int, str] = {
    15763: "X10 (SB)",
    15764: "X10 (EB)",
    15781: "X10 (INTB)",
    15782: "X10 (CNB)",
    15783: "X10 (NAB)",
    15784: "X10 (JPB)",
    15797: "X10 (CUSTB)",
    15798: "X10 (BRB)",
    15799: "X10 (KRBS)",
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
    Product.MILK_COFFEE: ProductDefinition(
        product=Product.MILK_COFFEE,
        name="Milkcoffee",
        strength=StrengthOption(arg=3, values=(1, 2, 3, 4, 5, 6, 7, 8, 9, 10), default=5),
        water=RangeOption(arg=4, min=25, max=240, step=5, default=90),
        temperature=TemperatureOption(
            arg=7,
            options=(
                Temperature.LOW,
                Temperature.NORMAL,
                Temperature.HIGH,
            ),
            default=Temperature.NORMAL,
        ),
        milk=RangeOption(arg=5, min=0, max=45, step=1, default=7),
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
        milk=RangeOption(arg=5, min=0, max=45, step=1, default=4),
        milk_break=RangeOption(arg=11, min=0, max=60, step=1, default=20),
    ),
    Product.MILK_FOAM: ProductDefinition(
        product=Product.MILK_FOAM, name="Milk Foam", milk=RangeOption(arg=5, min=0, max=45, step=1, default=0)
    ),
    Product.MILK_PORTION: ProductDefinition(
        product=Product.MILK_PORTION, name="Milk", milk=RangeOption(arg=5, min=0, max=45, step=1, default=20)
    ),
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
    Product.CAFE_BARISTA: ProductDefinition(
        product=Product.CAFE_BARISTA,
        name="Americano",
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
        name="Lungo",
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
    Product.FLAT_WHITE: ProductDefinition(
        product=Product.FLAT_WHITE,
        name="Flat White",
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
        milk=RangeOption(arg=5, min=0, max=45, step=1, default=14),
    ),
    Product.TWO_ESPRESSI_ENA: ProductDefinition(product=Product.TWO_ESPRESSI_ENA, name="2x Espresso"),
    Product.TWO_COFFEES_ENA: ProductDefinition(product=Product.TWO_COFFEES_ENA, name="2x Coffee"),
    Product.TWO_CAFE_BARISTAS: ProductDefinition(product=Product.TWO_CAFE_BARISTAS, name="2x Americano"),
    Product.TWO_LUNGOS: ProductDefinition(product=Product.TWO_LUNGOS, name="2x Lungo"),
    Product.TWO_CAPPUCCINI: ProductDefinition(product=Product.TWO_CAPPUCCINI, name="2x Cappuccino"),
    Product.TWO_LATTE_MACCHIATI: ProductDefinition(product=Product.TWO_LATTE_MACCHIATI, name="2x Latte Macchiato"),
    Product.TWO_MILK_COFFEES: ProductDefinition(product=Product.TWO_MILK_COFFEES, name="2x Milkcoffee"),
    Product.TWO_FLAT_WHITES: ProductDefinition(product=Product.TWO_FLAT_WHITES, name="2x Flat White"),
    Product.TWO_MILK_PORTIONS: ProductDefinition(product=Product.TWO_MILK_PORTIONS, name="2x Milk"),
    Product.TWO_MILK_FOAM: ProductDefinition(product=Product.TWO_MILK_FOAM, name="2x Milk Foam"),
}
