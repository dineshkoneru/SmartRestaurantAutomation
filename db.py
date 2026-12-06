"""Menu + orders database (SQLite, no setup needed)."""
import sqlite3

DB_FILE = "restaurant.db"

SEED_MENU = [
    # (name, category, price, veg, spicy)
    ("Veg Biryani", "Main", 160, 1, 2),
    ("Chicken Biryani", "Main", 220, 0, 3),
    ("Paneer Butter Masala", "Main", 190, 1, 1),
    ("Butter Chicken", "Main", 240, 0, 1),
    ("Masala Dosa", "Tiffin", 90, 1, 1),
    ("Idli (3 pcs)", "Tiffin", 60, 1, 0),
    ("Plain Naan", "Bread", 40, 1, 0),
    ("Butter Naan", "Bread", 50, 1, 0),
    ("Veg Fried Rice", "Chinese", 140, 1, 1),
    ("Chicken 65", "Starter", 180, 0, 3),
    ("Gobi Manchurian", "Starter", 130, 1, 2),
    ("Mango Lassi", "Drink", 70, 1, 0),
    ("Masala Chai", "Drink", 25, 1, 0),
    ("Cold Coffee", "Drink", 80, 1, 0),
    ("Gulab Jamun (2 pcs)", "Dessert", 60, 1, 0),
    ("Ice Cream Scoop", "Dessert", 50, 1, 0),
]


def connect():
    conn = sqlite3.connect(DB_FILE)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    with connect() as c:
        c.executescript("""
        CREATE TABLE IF NOT EXISTS menu (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            category TEXT NOT NULL,
            price INTEGER NOT NULL,
            veg INTEGER NOT NULL,
            spicy INTEGER NOT NULL,      -- 0 mild .. 3 very spicy
            available INTEGER NOT NULL DEFAULT 1
        );
        CREATE TABLE IF NOT EXISTS orders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            customer TEXT,
            total INTEGER NOT NULL,
            status TEXT NOT NULL DEFAULT 'New',   -- New / Preparing / Ready / Delivered
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        );
        CREATE TABLE IF NOT EXISTS order_items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            order_id INTEGER NOT NULL REFERENCES orders(id),
            item_id INTEGER NOT NULL REFERENCES menu(id),
            qty INTEGER NOT NULL,
            note TEXT
        );
        """)
        if c.execute("SELECT COUNT(*) FROM menu").fetchone()[0] == 0:
            c.executemany(
                "INSERT INTO menu (name, category, price, veg, spicy) VALUES (?,?,?,?,?)",
                SEED_MENU,
            )


def get_menu():
    with connect() as c:
        return [dict(r) for r in c.execute("SELECT * FROM menu WHERE available=1")]


def save_order(customer, cart):
    """cart = [{'item_id': int, 'qty': int, 'note': str, 'price': int}, ...]"""
    total = sum(i["price"] * i["qty"] for i in cart)
    with connect() as c:
        cur = c.execute("INSERT INTO orders (customer, total) VALUES (?, ?)", (customer, total))
        oid = cur.lastrowid
        c.executemany(
            "INSERT INTO order_items (order_id, item_id, qty, note) VALUES (?,?,?,?)",
            [(oid, i["item_id"], i["qty"], i.get("note", "")) for i in cart],
        )
    return oid


def get_orders(exclude_status=None):
    with connect() as c:
        q = "SELECT * FROM orders"
        args = ()
        if exclude_status:
            q += " WHERE status != ?"
            args = (exclude_status,)
        orders = [dict(r) for r in c.execute(q + " ORDER BY id DESC", args)]
        for o in orders:
            o["items"] = [dict(r) for r in c.execute(
                """SELECT m.name, oi.qty, oi.note FROM order_items oi
                   JOIN menu m ON m.id = oi.item_id WHERE oi.order_id = ?""", (o["id"],))]
    return orders


def update_status(order_id, status):
    with connect() as c:
        c.execute("UPDATE orders SET status=? WHERE id=?", (status, order_id))


if __name__ == "__main__":
    init_db()
    print(f"Menu ready with {len(get_menu())} items.")