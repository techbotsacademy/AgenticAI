
import sqlite3
from contextlib import closing

from config import DATABASE_DIR, DATABASE_PATH


# -------------------------------
# DATABASE CONNECTION
# -------------------------------

def get_connection():
    DATABASE_DIR.mkdir(parents=True, exist_ok=True)
    return sqlite3.connect(DATABASE_PATH)


# -------------------------------
# INITIALIZE DATABASE
# -------------------------------


def initialize_database():
    with closing(get_connection()) as connection:

        connection.execute("""
            CREATE TABLE IF NOT EXISTS household_inventory (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                household_id TEXT NOT NULL,
                item_name TEXT NOT NULL,
                quantity REAL NOT NULL,
                unit TEXT NOT NULL,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        connection.execute("""
            CREATE TABLE IF NOT EXISTS weekly_grocery_list (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                household_id TEXT NOT NULL,
                item_name TEXT NOT NULL,
                required_quantity REAL NOT NULL,
                unit TEXT NOT NULL,
                active INTEGER DEFAULT 1
            )
        """)

        connection.execute("""
            CREATE TABLE IF NOT EXISTS inventory_sync_log (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                household_id TEXT NOT NULL,
                synced_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                item_count INTEGER NOT NULL
            )
        """)

        # Remove existing duplicate active grocery items.
        # Keep the earliest record.
        connection.execute("""
            DELETE FROM weekly_grocery_list
            WHERE active = 1
              AND id NOT IN (
                  SELECT MIN(id)
                  FROM weekly_grocery_list
                  WHERE active = 1
                  GROUP BY
                      household_id,
                      LOWER(TRIM(item_name)),
                      LOWER(TRIM(unit))
              )
        """)

        # Prevent duplicate active grocery items in future.
        connection.execute("""
            CREATE UNIQUE INDEX IF NOT EXISTS
            idx_unique_active_weekly_items
            ON weekly_grocery_list (
                household_id,
                LOWER(TRIM(item_name)),
                LOWER(TRIM(unit))
            )
            WHERE active = 1
        """)

        # Ideal weekly household inventory
        connection.execute("""
            CREATE TABLE IF NOT EXISTS ideal_inventory (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                household_id TEXT NOT NULL,
                item_name TEXT NOT NULL,
                target_quantity REAL NOT NULL,
                unit TEXT NOT NULL,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(household_id, item_name, unit)
            )
        """)

        # Add source tracking to existing weekly grocery table
        columns = [
            row[1]
            for row in connection.execute(
                "PRAGMA table_info(weekly_grocery_list)"
            ).fetchall()
        ]

        if "source" not in columns:
            connection.execute("""
                ALTER TABLE weekly_grocery_list
                ADD COLUMN source TEXT NOT NULL DEFAULT 'manual'
            """)



        connection.commit()

# -------------------------------
# SAVE FRIDGE INVENTORY
# -------------------------------

def save_inventory(household_id, items):

    with closing(get_connection()) as connection:

        connection.execute(
            "DELETE FROM household_inventory WHERE household_id = ?",
            (household_id,)
        )

        for item in items:
            connection.execute("""
                INSERT INTO household_inventory
                (household_id, item_name, quantity, unit)
                VALUES (?, ?, ?, ?)
            """, (
                household_id,
                item.name,
                item.quantity,
                item.unit
            ))

        connection.execute("""
            INSERT INTO inventory_sync_log
            (household_id, item_count)
            VALUES (?, ?)
        """, (household_id, len(items)))

        connection.commit()


# -------------------------------
# GET FRIDGE INVENTORY
# -------------------------------

def get_inventory(household_id):

    with closing(get_connection()) as connection:

        connection.row_factory = sqlite3.Row

        rows = connection.execute("""
            SELECT item_name, quantity, unit
            FROM household_inventory
            WHERE household_id = ?
        """, (household_id,)).fetchall()

        return [dict(row) for row in rows]


# -------------------------------
# ADD WEEKLY GROCERY ITEM
# -------------------------------

def add_weekly_grocery_item(
    household_id,
    item_name,
    quantity,
    unit,
    minimum_stock=None,
    source="manual"
):
    with closing(get_connection()) as connection:
        existing = connection.execute("""
            SELECT id
            FROM weekly_grocery_list
            WHERE household_id = ?
              AND LOWER(TRIM(item_name)) = LOWER(TRIM(?))
              AND LOWER(TRIM(unit)) = LOWER(TRIM(?))
              AND active = 1
            ORDER BY id
        """, (household_id, item_name, unit)).fetchall()

        if existing:
            keep_id = existing[0][0]

            connection.execute("""
                UPDATE weekly_grocery_list
                SET required_quantity = ?, source = ?
                WHERE id = ?
            """, (quantity, source, keep_id))

            connection.execute("""
                DELETE FROM weekly_grocery_list
                WHERE household_id = ?
                  AND LOWER(TRIM(item_name)) = LOWER(TRIM(?))
                  AND LOWER(TRIM(unit)) = LOWER(TRIM(?))
                  AND active = 1
                  AND id != ?
            """, (household_id, item_name, unit, keep_id))

        else:
            connection.execute("""
                INSERT INTO weekly_grocery_list
                (household_id, item_name, required_quantity, unit, active, source)
                VALUES (?, ?, ?, ?, 1, ?)
            """, (household_id, item_name, quantity, unit, source))

        connection.commit()


# -------------------------------
# GET WEEKLY GROCERY LIST
# -------------------------------

def get_weekly_grocery_list(household_id):
    with closing(get_connection()) as connection:
        connection.row_factory = sqlite3.Row

        rows = connection.execute("""
            SELECT item_name, required_quantity, unit, source
            FROM weekly_grocery_list
            WHERE household_id = ? AND active = 1
        """, (household_id,)).fetchall()

        return [dict(row) for row in rows]
# -------------------------------
# IDEAL INVENTORY MANAGEMENT
# -------------------------------

def add_ideal_inventory_item(
    household_id,
    item_name,
    quantity,
    unit
):
    with closing(get_connection()) as connection:
        connection.execute("""
            INSERT INTO ideal_inventory
            (household_id, item_name, target_quantity, unit)
            VALUES (?, ?, ?, ?)
            ON CONFLICT(household_id, item_name, unit)
            DO UPDATE SET
                target_quantity = excluded.target_quantity,
                updated_at = CURRENT_TIMESTAMP
        """, (
            household_id,
            item_name.strip(),
            quantity,
            unit.strip()
        ))

        connection.commit()


def get_ideal_inventory(household_id):
    with closing(get_connection()) as connection:
        connection.row_factory = sqlite3.Row

        rows = connection.execute("""
            SELECT item_name, target_quantity, unit
            FROM ideal_inventory
            WHERE household_id = ?
            ORDER BY item_name
        """, (household_id,)).fetchall()

        return [dict(row) for row in rows]


def delete_ideal_inventory_item(
    household_id,
    item_name,
    unit
):
    with closing(get_connection()) as connection:
        cursor = connection.execute("""
            DELETE FROM ideal_inventory
            WHERE household_id = ?
              AND LOWER(item_name) = LOWER(?)
              AND LOWER(unit) = LOWER(?)
        """, (household_id, item_name, unit))

        connection.commit()
        return cursor.rowcount > 0

    
def deactivate_ideal_generated_items(household_id):
    with closing(get_connection()) as connection:
        connection.execute("""
            UPDATE weekly_grocery_list
            SET active = 0
            WHERE household_id = ?
              AND source = 'ideal_inventory'
              AND active = 1
        """, (household_id,))

        connection.commit()



