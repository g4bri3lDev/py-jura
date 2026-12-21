#!/usr/bin/env python3
"""
Update the machine definitions from the configs bundled with J.O.E. 5.

The app ships them as `machine_configs.zip`, which contains `machines.json`
(article number -> machine family) and one `<family>.json` per family.

Existing family modules only get new article tables. Their products, alerts and
maintenance slots came from the older XML files, and the JSON cannot replace those:
it has no alerts and no slot order. New families take products from the JSON, and
alerts and maintenance slots from a template family.

Usage:
  python scripts/generate_machines.py <unpacked machineConfigs directory>
  ruff format src/py_jura/machines
"""

from __future__ import annotations

import argparse
import ast
import json
import re
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

from py_jura.products import Product, Temperature

_MACHINES_DIR = Path(__file__).parent.parent / "src" / "py_jura" / "machines"
_DEFAULT_TEMPLATE = "ef1096"
_ARTICLE_TABLES = re.compile(
    r"^ARTICLE_NUMBERS: [^\n]*= \(.*?\)\n\s*^ARTICLE_NAMES: [^\n]*= \{.*?\}\n", re.MULTILINE | re.DOTALL
)


def load_articles(machines: dict[str, Any]) -> dict[str, dict[int, str]]:
    """Return {module name: {article number: model name}} without demo and test entries."""
    families: dict[str, dict[int, str]] = defaultdict(dict)
    for article, entries in machines["machines"].items():
        for entry in entries:
            if not entry["model"].lower().startswith(("demo", "test")):
                families[entry["ef"].lower()][int(article)] = entry["model"].strip()
    return dict(families)


def _article_tables(articles: dict[int, str]) -> str:
    numbers = "".join(f"    {a},\n" for a in sorted(articles))
    names = "".join(f"    {a}: {json.dumps(articles[a], ensure_ascii=False)},\n" for a in sorted(articles))
    return f"ARTICLE_NUMBERS: tuple[int, ...] = (\n{numbers})\n\nARTICLE_NAMES: dict[int, str] = {{\n{names}}}\n"


def read_articles(source: str) -> dict[int, str]:
    """Read ARTICLE_NAMES from an existing family module."""
    for node in ast.parse(source).body:
        if isinstance(node, ast.AnnAssign) and ast.unparse(node.target) == "ARTICLE_NAMES" and node.value:
            articles: dict[int, str] = ast.literal_eval(node.value)
            return articles
    raise ValueError("Could not find ARTICLE_NAMES")


def update_articles(source: str, articles: dict[int, str]) -> str:
    """Replace the article tables in an existing family module."""
    source, count = _ARTICLE_TABLES.subn(lambda _: _article_tables(articles), source)
    if count != 1:
        raise ValueError("Could not find the article tables")
    return source


def _render_range(option: dict[str, str], default: str, arg: int) -> str:
    return (
        f"RangeOption(arg={arg}, min={int(option['min'])}, max={int(option['max'])}, "
        f"step={int(option['step'])}, default={int(default)})"
    )


def _render_product(config: dict[str, Any]) -> str | None:
    """Render one product, or return None if its code is not a known Product."""
    try:
        product = Product(int(config["code"], 16))
    except ValueError:
        return None

    args = [f"product=Product.{product.name}", f"name={json.dumps(config['name'].strip())}"]
    if "coffeeStrength" in config:
        values = tuple(dict.fromkeys(item["value"] for item in config["coffeeStrength"]))
        args.append(f"strength=StrengthOption(arg=3, values={values}, default={config['defaultCoffeeStrength']})")
    if "waterAmount" in config:
        args.append("water=" + _render_range(config["waterAmount"], config["defaultWaterAmount"], 4))
    if config.get("temperature"):
        options = "".join(f"Temperature.{Temperature(item['value']).name}, " for item in config["temperature"])
        default = Temperature(config["defaultTemperature"]).name
        args.append(f"temperature=TemperatureOption(arg=7, options=({options}), default=Temperature.{default})")
    if "milkAmount" in config:
        args.append("milk=" + _render_range(config["milkAmount"], config["defaultMilkAmount"], 5))
    if "milkBreak" in config:
        args.append("milk_break=" + _render_range(config["milkBreak"], config["defaultMilkBreak"], 11))
    return f"    Product.{product.name}: ProductDefinition({', '.join(args)}),\n"


def render_family(module: str, articles: dict[int, str], config: dict[str, Any], template: str) -> str:
    """Render a new family module that shares alerts and maintenance slots with `template`."""
    products = "".join(filter(None, map(_render_product, config["products"])))
    model = Counter(articles.values()).most_common(1)[0][0]
    names = [
        n
        for n in ("Product", "ProductDefinition", "RangeOption", "StrengthOption", "Temperature", "TemperatureOption")
        if re.search(rf"\b{n}\b", products + "Product ProductDefinition")
    ]
    return f'''"""
Machine definition for JURA {model} - {module.upper()}.

Alerts and maintenance slots are assumed to match {template.upper()}: J.O.E. 5 does not list them per family.
"""

from __future__ import annotations

from py_jura.machines.{template} import ALERTS, MAINTENANCE_COUNTER_TYPES, MAINTENANCE_PERCENT_TYPES
from py_jura.products import {", ".join(names)}

__all__ = [
    "ALERTS",
    "ARTICLE_NAMES",
    "ARTICLE_NUMBERS",
    "MAINTENANCE_COUNTER_TYPES",
    "MAINTENANCE_PERCENT_TYPES",
    "PRODUCTS",
]

{_article_tables(articles)}
PRODUCTS: dict[Product, ProductDefinition] = {{
{products}}}
'''


def generate(config_dir: Path, out_dir: Path) -> None:
    """Update existing family modules in `out_dir` and create missing ones."""
    families = load_articles(json.loads((config_dir / "machines.json").read_text(encoding="utf-8")))
    configs = {p.stem.lower(): p for p in config_dir.glob("*.json")}
    existing = {p.stem: p for p in out_dir.glob("ef*.py")}

    listed = {article for articles in families.values() for article in articles}

    for module, path in existing.items():
        source = path.read_text(encoding="utf-8")
        # Keep articles the new list no longer names, e.g. because they became demo units
        kept = {a: name for a, name in read_articles(source).items() if a not in listed}
        path.write_text(update_articles(source, kept | families.get(module, {})), encoding="utf-8")

    for module in sorted(families.keys() - existing.keys()):
        base = re.sub(r"v\d+$", "", module)
        template = base if base in existing else _DEFAULT_TEMPLATE
        config = json.loads(configs[module].read_text(encoding="utf-8"))
        source = render_family(module, families[module], config, template)
        (out_dir / f"{module}.py").write_text(source, encoding="utf-8")
        print(f"Created {module} ({len(families[module])} articles, template {template})")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("config_dir", type=Path)
    parser.add_argument("--out-dir", type=Path, default=_MACHINES_DIR)
    arguments = parser.parse_args()
    generate(arguments.config_dir, arguments.out_dir)
