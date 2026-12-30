
import sqlite3
import json
import uuid
from datetime import datetime

from database.db import get_connection


def initialize_order_tables():
    """Create cart and order approval tables."""

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS grocery_carts (
            cart_id TEXT PRIMARY KEY,
            household_id TEXT NOT NULL,
            platform TEXT NOT NULL,
            items_json TEXT NOT NULL,
            subtotal REAL NOT NULL,
            delivery_fee REAL NOT NULL,
            handling_fee REAL NOT NULL,
            discount REAL NOT NULL,
            final_amount REAL NOT NULL,
            status TEXT NOT NULL,
            created_at TEXT NOT NULL
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS order_history (
            order_id TEXT PRIMARY KEY,
            cart_id TEXT NOT NULL,
            household_id TEXT NOT NULL,
            status TEXT NOT NULL,
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL,
            FOREIGN KEY(cart_id) REFERENCES grocery_carts(cart_id)
        )
    """)

    conn.commit()
    conn.close()


def create_cart(
    household_id,
    platform,
    items,
    subtotal,
    delivery_fee,
    handling_fee,
    discount,
    final_amount
):
    """Save cart and create a pending approval record."""

    conn = get_connection()
    cursor = conn.cursor()

    cart_id = str(uuid.uuid4())
    order_id = str(uuid.uuid4())
    now = datetime.now().isoformat(timespec="seconds")

    cursor.execute("""
        INSERT INTO grocery_carts (
            cart_id, household_id, platform, items_json,
            subtotal, delivery_fee, handling_fee,
            discount, final_amount, status, created_at
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        cart_id,
        household_id,
        platform,
        json.dumps(items),
        subtotal,
        delivery_fee,
        handling_fee,
        discount,
        final_amount,
        "PENDING_APPROVAL",
        now
    ))

    cursor.execute("""
        INSERT INTO order_history (
            order_id, cart_id, household_id,
            status, created_at, updated_at
        )
        VALUES (?, ?, ?, ?, ?, ?)
    """, (
        order_id,
        cart_id,
        household_id,
        "PENDING_APPROVAL",
        now,
        now
    ))

    conn.commit()
    conn.close()

    return {
        "message": "Cart created. Approval is required before ordering.",
        "cart_id": cart_id,
        "order_id": order_id,
        "household_id": household_id,
        "platform": platform,
        "final_amount": final_amount,
        "status": "PENDING_APPROVAL"
    }


def get_cart(cart_id):

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute(
        "SELECT * FROM grocery_carts WHERE cart_id = ?",
        (cart_id,)
    )

    row = cursor.fetchone()
    conn.close()

    if not row:
        return None

    return {
        "cart_id": row[0],
        "household_id": row[1],
        "platform": row[2],
        "items": json.loads(row[3]),
        "subtotal": row[4],
        "delivery_fee": row[5],
        "handling_fee": row[6],
        "discount": row[7],
        "final_amount": row[8],
        "status": row[9],
        "created_at": row[10]
    }


def update_order_status(cart_id, decision):
    """Approve or reject a pending cart."""

    decision = decision.upper()

    if decision not in ["APPROVED", "REJECTED"]:
        return {
            "error": "Decision must be APPROVED or REJECTED"
        }

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT household_id, status
        FROM grocery_carts
        WHERE cart_id = ?
    """, (cart_id,))

    cart = cursor.fetchone()

    if not cart:
        conn.close()
        return {"error": "Cart not found"}

    if cart[1] != "PENDING_APPROVAL":
        conn.close()
        return {
            "error": "This cart has already been processed",
            "current_status": cart[1]
        }

    now = datetime.now().isoformat(timespec="seconds")

    cursor.execute("""
        UPDATE grocery_carts
        SET status = ?
        WHERE cart_id = ?
    """, (decision, cart_id))

    cursor.execute("""
        UPDATE order_history
        SET status = ?, updated_at = ?
        WHERE cart_id = ?
    """, (decision, now, cart_id))

    conn.commit()
    conn.close()

    return {
        "cart_id": cart_id,
        "status": decision,
        "message": (
            "Cart approved. No external order has been placed."
            if decision == "APPROVED"
            else "Cart rejected."
        )
    }


def get_order_history(household_id):
    """
    Retrieve complete order history, including purchased items
    and cart price details.
    """

    conn = get_connection()
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()

    cursor.execute("""
        SELECT
            h.order_id,
            h.cart_id,
            h.status,
            h.created_at,
            h.updated_at,
            c.platform,
            c.items_json,
            c.subtotal,
            c.delivery_fee,
            c.handling_fee,
            c.discount,
            c.final_amount
        FROM order_history h
        JOIN grocery_carts c
            ON h.cart_id = c.cart_id
        WHERE h.household_id = ?
        ORDER BY h.created_at DESC
    """, (household_id,))

    rows = cursor.fetchall()
    conn.close()

    orders = []

    for row in rows:
        try:
            items = json.loads(row["items_json"])
        except (TypeError, json.JSONDecodeError):
            items = []

        orders.append({
            "order_id": row["order_id"],
            "cart_id": row["cart_id"],
            "status": row["status"],
            "created_at": row["created_at"],
            "updated_at": row["updated_at"],
            "platform": row["platform"],
            "items": items,
            "subtotal": row["subtotal"],
            "delivery_fee": row["delivery_fee"],
            "handling_fee": row["handling_fee"],
            "discount": row["discount"],
            "final_amount": row["final_amount"]
        })

    return orders
