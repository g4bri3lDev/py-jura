"""
Machine definition for JURA XP10 (EA) - EF1143.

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
    15857,
    15858,
    15868,
    15869,
)

ARTICLE_NAMES: dict[int, str] = {
    15857: "XP10 (EA)",
    15858: "XP10c (EA)",
    15868: "XP10 (SA)",
    15869: "XP10c (SA)",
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
        milk=RangeOption(arg=5, min=0, max=45, step=1, default=4),
        milk_break=RangeOption(arg=11, min=0, max=60, step=1, default=20),
    ),
    Product.MILK_FOAM: ProductDefinition(
        product=Product.MILK_FOAM, name="Milk Foam", milk=RangeOption(arg=5, min=0, max=45, step=1, default=0)
    ),
    Product.MILK_PORTION: ProductDefinition(
        product=Product.MILK_PORTION, name="Milk Portion", milk=RangeOption(arg=5, min=0, max=45, step=1, default=20)
    ),
    Product.POT: ProductDefinition(
        product=Product.POT,
        name="Pot",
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
            default=Temperature.HIGH,
        ),
    ),
    Product.CAFE_BARISTA: ProductDefinition(
        product=Product.CAFE_BARISTA,
        name="Americano",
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
        name="Lungo",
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
    Product.CORTADO: ProductDefinition(
        product=Product.CORTADO,
        name="Cortado",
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
        milk=RangeOption(arg=5, min=0, max=45, step=1, default=2),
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
            default=Temperature.NORMAL,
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
        milk=RangeOption(arg=5, min=0, max=120, step=1, default=14),
    ),
    Product.ESPRESSO_DOPPIO: ProductDefinition(
        product=Product.ESPRESSO_DOPPIO,
        name="Espresso doppio",
        strength=StrengthOption(arg=3, values=(1, 2, 3, 4, 5, 6, 7, 8, 9, 10), default=8),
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
    Product.LATTE_MACCHIATO_BIG: ProductDefinition(
        product=Product.LATTE_MACCHIATO_BIG,
        name="XL Latte Macchiato",
        strength=StrengthOption(arg=3, values=(1, 2, 3, 4, 5, 6, 7, 8, 9, 10), default=8),
        water=RangeOption(arg=4, min=50, max=480, step=5, default=80),
        temperature=TemperatureOption(
            arg=7,
            options=(
                Temperature.LOW,
                Temperature.NORMAL,
                Temperature.HIGH,
            ),
            default=Temperature.HIGH,
        ),
        milk=RangeOption(arg=5, min=0, max=90, step=1, default=8),
        milk_break=RangeOption(arg=11, min=0, max=60, step=1, default=20),
    ),
    Product.XL_LUNGO: ProductDefinition(
        product=Product.XL_LUNGO,
        name="XL Lungo",
        strength=StrengthOption(arg=3, values=(1, 2, 3, 4, 5, 6, 7, 8, 9, 10), default=5),
        water=RangeOption(arg=4, min=50, max=480, step=5, default=180),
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
    Product.TWO_ESPRESSI: ProductDefinition(product=Product.TWO_ESPRESSI, name="2 Espressi"),
    Product.TWO_COFFEES: ProductDefinition(product=Product.TWO_COFFEES, name="2 Coffee"),
    Product.TWO_CAPPUCCINI: ProductDefinition(
        product=Product.TWO_CAPPUCCINI,
        name="2 Cappuccini",
        water=RangeOption(arg=4, min=25, max=240, step=5, default=60),
        temperature=TemperatureOption(
            arg=7,
            options=(
                Temperature.NORMAL,
                Temperature.HIGH,
            ),
            default=Temperature.NORMAL,
        ),
    ),
    Product.TWO_MILK_COFFEES: ProductDefinition(
        product=Product.TWO_MILK_COFFEES,
        name="2 Milkcoffee",
        water=RangeOption(arg=4, min=25, max=240, step=5, default=100),
        temperature=TemperatureOption(
            arg=7,
            options=(
                Temperature.NORMAL,
                Temperature.HIGH,
            ),
            default=Temperature.NORMAL,
        ),
        milk=RangeOption(arg=5, min=0, max=120, step=1, default=10),
    ),
    Product.TWO_ESPRESSO_MACCHIATI: ProductDefinition(
        product=Product.TWO_ESPRESSO_MACCHIATI, name="2 Espresso Macchiati"
    ),
    Product.TWO_LATTE_MACCHIATI: ProductDefinition(
        product=Product.TWO_LATTE_MACCHIATI,
        name="2 Latte Macchiati",
        water=RangeOption(arg=4, min=25, max=240, step=5, default=45),
        temperature=TemperatureOption(
            arg=7,
            options=(
                Temperature.NORMAL,
                Temperature.HIGH,
            ),
            default=Temperature.HIGH,
        ),
        milk=RangeOption(arg=5, min=0, max=120, step=1, default=4),
        milk_break=RangeOption(arg=11, min=0, max=60, step=1, default=20),
    ),
    Product.TWO_MILK_FOAM: ProductDefinition(product=Product.TWO_MILK_FOAM, name="2 Milk Foam"),
    Product.TWO_MILK_PORTIONS: ProductDefinition(
        product=Product.TWO_MILK_PORTIONS,
        name="2 Portion Milk",
        milk=RangeOption(arg=5, min=1, max=120, step=1, default=20),
    ),
    Product.TWO_CAFE_BARISTAS: ProductDefinition(product=Product.TWO_CAFE_BARISTAS, name="2 Americano"),
    Product.TWO_LUNGOS: ProductDefinition(product=Product.TWO_LUNGOS, name="2 Lungo"),
    Product.TWO_CORTADOS: ProductDefinition(product=Product.TWO_CORTADOS, name="2 Cortado"),
    Product.TWO_FLAT_WHITES: ProductDefinition(
        product=Product.TWO_FLAT_WHITES,
        name="2 Flat White",
        water=RangeOption(arg=4, min=25, max=240, step=5, default=60),
        temperature=TemperatureOption(
            arg=7,
            options=(
                Temperature.NORMAL,
                Temperature.HIGH,
            ),
            default=Temperature.HIGH,
        ),
        milk=RangeOption(arg=5, min=0, max=120, step=1, default=14),
    ),
}
