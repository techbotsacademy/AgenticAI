
import math
from integrations.coupon_engine import apply_coupon


def compare_platform_prices(shopping_list):
    """
    Demonstration cart comparison.
    All prices and fees are sample values, not live platform quotes.
    """

    sample_prices = {
        "milk": {
            "unit": "ml",
            "pack_size": 500,
            "prices": {
                "Blinkit": 30,
                "Zepto": 32,
                "Swiggy Instamart": 29
            }
        },
        "rice": {
            "unit": "kg",
            "pack_size": 1,
            "prices": {
                "Blinkit": 60,
                "Zepto": 58,
                "Swiggy Instamart": 62
            }
        },
        "apple": {
            "unit": "pieces",
            "pack_size": 1,
            "prices": {
                "Blinkit": 20,
                "Zepto": 22,
                "Swiggy Instamart": 19
            }
        },
        "eggs": {
            "unit": "pieces",
            "pack_size": 6,
            "prices": {
                "Blinkit": 48,
                "Zepto": 46,
                "Swiggy Instamart": 50
            }
        }
    }

    platform_fees = {
        "Blinkit": {
            "delivery_fee": 20,
            "handling_fee": 5
        },
        "Zepto": {
            "delivery_fee": 25,
            "handling_fee": 4
        },
        "Swiggy Instamart": {
            "delivery_fee": 15,
            "handling_fee": 6
        }
    }

    platform_subtotals = {
        platform: 0 for platform in platform_fees
    }

    item_results = []
    unavailable_items = []

    for item in shopping_list:
        name = item["name"].strip().lower()
        quantity = item["missing_quantity"]
        unit = item["unit"].strip().lower()

        product = sample_prices.get(name)

        if not product:
            unavailable_items.append(item["name"])
            continue

        if unit != product["unit"]:
            unavailable_items.append(item["name"])
            continue

        packs = math.ceil(quantity / product["pack_size"])
        prices = product["prices"]

        item_results.append({
            "name": item["name"],
            "quantity_needed": quantity,
            "unit": item["unit"],
            "packs_needed": packs,
            "platform_prices": {
                platform: round(price * packs, 2)
                for platform, price in prices.items()
            }
        })

        for platform, price in prices.items():
            platform_subtotals[platform] += price * packs

    comparison = []

    for platform, subtotal in platform_subtotals.items():
        fees = platform_fees[platform]

        coupon_result = apply_coupon(platform, subtotal)
        discount = coupon_result["discount"]

        final_amount = (
            subtotal
            + fees["delivery_fee"]
            + fees["handling_fee"]
            - discount
        )

        comparison.append({
            "platform": platform,
            "item_subtotal": round(subtotal, 2),
            "delivery_fee": fees["delivery_fee"],
            "handling_fee": fees["handling_fee"],
            "coupon_code": coupon_result["coupon_code"],
            "discount": discount,
            "coupon_message": coupon_result["message"],
            "final_payable": round(final_amount, 2)
        })

    comparison.sort(key=lambda x: x["final_payable"])

    return {
        "notice": "All prices, fees and discounts are demonstration values, not live platform quotes.",
        "items": item_results,
        "unavailable_items": unavailable_items,
        "comparison": comparison,
        "cheapest_platform": comparison[0]["platform"] if comparison else None,
        "lowest_final_amount": comparison[0]["final_payable"] if comparison else None
    }
