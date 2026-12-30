
def apply_coupon(platform, subtotal):
    """
    Apply sample platform coupons.
    These are simulated coupons, not real offers.
    """

    coupons = {
        "Blinkit": {
            "code": "BLINKIT10",
            "discount_type": "percentage",
            "discount_value": 10,
            "minimum_order": 100,
            "maximum_discount": 30
        },
        "Zepto": {
            "code": "ZEPTO20",
            "discount_type": "flat",
            "discount_value": 20,
            "minimum_order": 150,
            "maximum_discount": 20
        },
        "Swiggy Instamart": {
            "code": "INSTAMART15",
            "discount_type": "percentage",
            "discount_value": 15,
            "minimum_order": 100,
            "maximum_discount": 40
        }
    }

    coupon = coupons.get(platform)

    if not coupon:
        return {"discount": 0, "coupon_code": None, "message": "No coupon available"}

    if subtotal < coupon["minimum_order"]:
        return {
            "discount": 0,
            "coupon_code": None,
            "message": f"Minimum order of Rs. {coupon['minimum_order']} required"
        }

    if coupon["discount_type"] == "percentage":
        discount = subtotal * coupon["discount_value"] / 100
    else:
        discount = coupon["discount_value"]

    discount = min(discount, coupon["maximum_discount"], subtotal)

    return {
        "discount": round(discount, 2),
        "coupon_code": coupon["code"],
        "message": "Sample coupon applied successfully"
    }
