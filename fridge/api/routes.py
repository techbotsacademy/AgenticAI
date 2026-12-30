
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from integrations.platform_comparison import compare_platform_prices

from api.schemas import (
    MissingItemsRequest,
    InventorySyncRequest,
    CreateCartRequest,
    OrderDecisionRequest
)

from database.db import (
    save_inventory,
    get_inventory,
    add_weekly_grocery_item,
    get_weekly_grocery_list,
    add_ideal_inventory_item,
    get_ideal_inventory,
    delete_ideal_inventory_item,
    deactivate_ideal_generated_items
)

from integrations.order_manager import (
    create_cart,
    get_cart,
    update_order_status,
    get_order_history
)

from grocery_agent.missing_items import calculate_missing_items
from weekly_grocery.weekly_manager import generate_weekly_shopping_list


router = APIRouter(prefix="/api", tags=["Grocery Agent"])


# -------------------------------
# HEALTH CHECK
# -------------------------------

@router.get("/health")
def health_check():
    return {"status": "running"}


# -------------------------------
# FRIDGE INVENTORY
# -------------------------------

@router.post("/grocery/inventory")
def sync_inventory(request: InventorySyncRequest):
    save_inventory(request.household_id, request.items)

    return {
        "message": "Inventory synced successfully",
        "household_id": request.household_id,
        "item_count": len(request.items)
    }


@router.get("/grocery/inventory/{household_id}")
def read_inventory(household_id: str):
    return {
        "household_id": household_id,
        "items": get_inventory(household_id)
    }


# -------------------------------
# RECIPE MISSING INGREDIENTS
# -------------------------------

@router.post("/recipe/missing-items")
def find_missing_items(request: MissingItemsRequest):
    inventory = request.inventory

    if inventory is None:
        stored_items = get_inventory(request.household_id)

        inventory = [
            type("InventoryItemData", (), {
                "name": item["item_name"],
                "quantity": item["quantity"],
                "unit": item["unit"]
            })()
            for item in stored_items
        ]

    try:
        missing = calculate_missing_items(
            request.recipe,
            inventory
        )

        return {
            "request_id": request.request_id,
            "recipe_name": request.recipe.recipe_name,
            "missing_items": missing
        }

    except Exception as error:
        raise HTTPException(
            status_code=400,
            detail=str(error)
        )


# -------------------------------
# WEEKLY GROCERY ITEM MODEL
# -------------------------------

class WeeklyGroceryItemRequest(BaseModel):
    household_id: str
    item_name: str
    quantity: float = Field(gt=0)
    unit: str


# -------------------------------
# IDEAL INVENTORY MODEL
# -------------------------------

class IdealInventoryRequest(BaseModel):
    household_id: str
    item_name: str
    quantity: float = Field(gt=0)
    unit: str


# -------------------------------
# ADD WEEKLY GROCERY ITEM
# -------------------------------

@router.post("/grocery/weekly-list")
def add_weekly_item(request: WeeklyGroceryItemRequest):

    add_weekly_grocery_item(
        household_id=request.household_id,
        item_name=request.item_name,
        quantity=request.quantity,
        unit=request.unit,
        minimum_stock=request.quantity,
        source="manual"
    )

    return {
        "message": "Weekly grocery item added",
        "item": request.item_name
    }


# -------------------------------
# VIEW WEEKLY GROCERY LIST
# -------------------------------

@router.get("/grocery/weekly-list/{household_id}")
def get_weekly_items(household_id: str):

    return {
        "household_id": household_id,
        "items": get_weekly_grocery_list(household_id)
    }


# -------------------------------
# GENERATE WEEKLY SHOPPING LIST
# -------------------------------

@router.get("/grocery/weekly-list/{household_id}/shopping")
def generate_weekly_list(household_id: str):

    return {
        "household_id": household_id,
        "shopping_list": generate_weekly_shopping_list(household_id)
    }


# -------------------------------
# COMPARE GROCERY PLATFORMS
# -------------------------------

@router.get("/grocery/weekly-list/{household_id}/compare")
def compare_grocery_platforms(household_id: str):

    shopping_list = generate_weekly_shopping_list(household_id)

    if not shopping_list:
        return {
            "household_id": household_id,
            "message": "No missing grocery items to purchase.",
            "comparison": []
        }

    result = compare_platform_prices(shopping_list)

    return {
        "household_id": household_id,
        **result
    }


# -------------------------------
# ADD IDEAL INVENTORY ITEM
# -------------------------------

@router.post("/grocery/ideal-inventory")
def add_ideal_item(request: IdealInventoryRequest):

    if not request.item_name.strip() or not request.unit.strip():
        raise HTTPException(
            status_code=400,
            detail="Item name and unit are required"
        )

    add_ideal_inventory_item(
        request.household_id,
        request.item_name,
        request.quantity,
        request.unit
    )

    return {
        "message": "Ideal inventory item saved successfully",
        "item": request.item_name,
        "target_quantity": request.quantity,
        "unit": request.unit
    }


# -------------------------------
# VIEW IDEAL INVENTORY
# -------------------------------

@router.get("/grocery/ideal-inventory/{household_id}")
def read_ideal_inventory(household_id: str):

    return {
        "household_id": household_id,
        "items": get_ideal_inventory(household_id)
    }


# -------------------------------
# DELETE IDEAL INVENTORY ITEM
# -------------------------------

@router.delete("/grocery/ideal-inventory/{household_id}")
def remove_ideal_item(
    household_id: str,
    item_name: str,
    unit: str
):

    deleted = delete_ideal_inventory_item(
        household_id,
        item_name,
        unit
    )

    if not deleted:
        raise HTTPException(
            status_code=404,
            detail="Ideal inventory item not found"
        )

    return {
        "message": "Ideal inventory item deleted",
        "item": item_name
    }


# -------------------------------
# COMPARE IDEAL VS ACTUAL INVENTORY
# -------------------------------

@router.get("/grocery/ideal-inventory/{household_id}/comparison")
def compare_ideal_inventory(household_id: str):

    ideal_items = get_ideal_inventory(household_id)
    actual_items = get_inventory(household_id)

    actual_lookup = {
        (
            item["item_name"].strip().lower(),
            item["unit"].strip().lower()
        ): item["quantity"]
        for item in actual_items
    }

    comparison = []

    for item in ideal_items:

        key = (
            item["item_name"].strip().lower(),
            item["unit"].strip().lower()
        )

        target = item["target_quantity"]
        available = actual_lookup.get(key, 0)

        missing = max(target - available, 0)

        comparison.append({
            "item_name": item["item_name"],
            "target_quantity": target,
            "available_quantity": available,
            "missing_quantity": missing,
            "unit": item["unit"],
            "status": "NEED_TO_BUY" if missing > 0 else "SUFFICIENT"
        })

    return {
        "household_id": household_id,
        "comparison": comparison,
        "missing_items_count": sum(
            1 for item in comparison
            if item["missing_quantity"] > 0
        )
    }


# -------------------------------
# GENERATE SHOPPING LIST FROM
# IDEAL INVENTORY
# -------------------------------

@router.post(
    "/grocery/ideal-inventory/{household_id}/generate-shopping-list"
)
def generate_ideal_shopping_list(household_id: str):

    ideal_items = get_ideal_inventory(household_id)
    actual_items = get_inventory(household_id)
    deactivate_ideal_generated_items(household_id)

    actual_lookup = {
        (
            item["item_name"].strip().lower(),
            item["unit"].strip().lower()
        ): item["quantity"]
        for item in actual_items
    }

    generated_items = []

    for item in ideal_items:

        key = (
            item["item_name"].strip().lower(),
            item["unit"].strip().lower()
        )

        target = item["target_quantity"]
        available = actual_lookup.get(key, 0)

        missing = max(target - available, 0)

        if missing > 0:

            add_weekly_grocery_item(
                household_id=household_id,
                item_name=item["item_name"],
                quantity=missing,
                unit=item["unit"],
                source="ideal_inventory"
            )

            generated_items.append({
                "item_name": item["item_name"],
                "quantity": missing,
                "unit": item["unit"]
            })

    return {
        "message": "Weekly shopping list generated successfully",
        "household_id": household_id,
        "generated_items": generated_items,
        "total_items": len(generated_items)
    }


# -------------------------------
# CART MANAGEMENT
# -------------------------------

@router.post("/grocery/cart")
def create_grocery_cart(request: CreateCartRequest):

    try:
        result = create_cart(
            household_id=request.household_id,
            platform=request.platform,
            items=request.items,
            subtotal=request.subtotal,
            delivery_fee=request.delivery_fee,
            handling_fee=request.handling_fee,
            discount=request.discount,
            final_amount=request.final_amount
        )

        return result

    except Exception as error:
        raise HTTPException(
            status_code=400,
            detail=str(error)
        )


# -------------------------------
# VIEW CART
# -------------------------------

@router.get("/grocery/cart/{cart_id}")
def read_cart(cart_id: str):

    cart = get_cart(cart_id)

    if not cart:
        raise HTTPException(
            status_code=404,
            detail="Cart not found"
        )

    return cart


# -------------------------------
# APPROVE OR REJECT CART
# -------------------------------

@router.post("/grocery/cart/{cart_id}/decision")
def decide_cart(cart_id: str, request: OrderDecisionRequest):

    result = update_order_status(
        cart_id,
        request.decision
    )

    if "error" in result:
        raise HTTPException(
            status_code=400,
            detail=result
        )

    return result


# -------------------------------
# ORDER HISTORY
# -------------------------------

@router.get("/grocery/orders/{household_id}")
def read_order_history(household_id: str):

    return {
        "household_id": household_id,
        "orders": get_order_history(household_id)
    }
