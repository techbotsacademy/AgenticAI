
from pydantic import BaseModel, Field
from typing import Optional, Literal

class Ingredient(BaseModel):
    name: str
    required_quantity: float = Field(gt=0)
    unit: str


class InventoryItem(BaseModel):
    name: str
    quantity: float = Field(ge=0)
    unit: str


class Recipe(BaseModel):
    recipe_id: str
    recipe_name: str
    ingredients: list[Ingredient]


class MissingItemsRequest(BaseModel):
    request_id: str
    household_id: str
    recipe: Recipe
    inventory: Optional[list[InventoryItem]] = None


class InventorySyncRequest(BaseModel):
    household_id: str
    items: list[InventoryItem]



class CreateCartRequest(BaseModel):
    household_id: str
    platform: str
    items: list[dict]
    subtotal: float
    delivery_fee: float
    handling_fee: float
    discount: float
    final_amount: float


class OrderDecisionRequest(BaseModel):
    decision: Literal["APPROVED", "REJECTED"]