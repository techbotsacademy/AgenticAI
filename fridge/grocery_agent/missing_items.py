
from config import UNIT_CONVERSIONS


def normalize_name(name):
    return name.strip().lower()


def convert_quantity(quantity, unit):
    unit = unit.strip().lower()

    if unit not in UNIT_CONVERSIONS:
        return None, None

    category, factor = UNIT_CONVERSIONS[unit]
    return quantity * factor, category


def calculate_missing_items(recipe, inventory):
    inventory_totals = {}

    for item in inventory:
        name = normalize_name(item.name)
        quantity, category = convert_quantity(item.quantity, item.unit)

        if quantity is None:
            continue

        key = (name, category)
        inventory_totals[key] = inventory_totals.get(key, 0) + quantity

    missing_items = []

    for ingredient in recipe.ingredients:
        name = normalize_name(ingredient.name)
        required, category = convert_quantity(
            ingredient.required_quantity,
            ingredient.unit
        )

        if required is None:
            missing_items.append({
                "name": ingredient.name,
                "required_quantity": ingredient.required_quantity,
                "available_quantity": 0,
                "missing_quantity": ingredient.required_quantity,
                "unit": ingredient.unit,
                "status": "unit_not_supported"
            })
            continue

        available = inventory_totals.get((name, category), 0)
        missing = max(0, required - available)

        factor = UNIT_CONVERSIONS[ingredient.unit.strip().lower()][1]

        missing_items.append({
            "name": ingredient.name,
            "required_quantity": ingredient.required_quantity,
            "available_quantity": round(available / factor, 3),
            "missing_quantity": round(missing / factor, 3),
            "unit": ingredient.unit,
            "status": "missing" if missing > 0 else "available"
        })

    return missing_items
