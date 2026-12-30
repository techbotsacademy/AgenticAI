
from database.db import (
    get_inventory,
    get_weekly_grocery_list
)



def generate_weekly_shopping_list(household_id):
    inventory = get_inventory(household_id)
    grocery_list = get_weekly_grocery_list(household_id)

    shopping_list = []

    for grocery in grocery_list:
        name = grocery["item_name"].strip().lower()
        unit = grocery["unit"].strip().lower()

        available = sum(
            item["quantity"]
            for item in inventory
            if item["item_name"].strip().lower() == name
            and item["unit"].strip().lower() == unit
        )

        required = grocery["required_quantity"]

        # Ideal inventory items already contain the missing quantity.
        # Manual items still need stock subtraction.
        if grocery.get("source") == "ideal_inventory":
            missing = required
        else:
            missing = max(0, required - available)

        if missing > 0:
            shopping_list.append({
                "name": grocery["item_name"],
                "required_quantity": required,
                "available_quantity": available,
                "missing_quantity": missing,
                "unit": grocery["unit"]
            })

    return shopping_list
