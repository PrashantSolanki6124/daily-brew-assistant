# order_tool/generate_data.py
# Generates ~1,000 realistic orders in orders.csv + tickets.csv and loads them into SQLite with indexes.
import csv
import os
import random
import sqlite3
from datetime import datetime, timedelta

random.seed(42)
os.makedirs("order_tool", exist_ok=True)

# Reference "today" matching the sample dataset dates (2026-11-26)
REF_NOW = datetime(2026, 11, 26, 14, 0, 0)

# Exact sample rows from the assignment PDF (must be preserved)
STARTER_ORDERS = [
    ["DB10231", "9876500011", "Asha R", "2026-11-20T10:12:00", "shipped", "Delhivery", "DL883201", "560034", "Cold Brew 6-pack x1", 540],
    ["DB10232", "9876500022", "Rohit K", "2026-11-21T14:40:00", "delivered", "BlueDart", "BD772110", "400050", "Beans 250g x2", 798],
    ["DB10233", "9876500011", "Asha R", "2026-11-25T09:05:00", "packed", "", "", "560034", "Instant Coffee x3", 747],
    ["DB10234", "9876500033", "Meera S", "2026-11-18T18:22:00", "returned", "Delhivery", "DL883355", "110017", "Cold Brew 6-pack x1", 540],
]

STARTER_TICKETS = [
    ["T501", "9876500011", "2026-11-26T11:00:00", "whatsapp", "where is my order??", "open"],
    ["T502", "9876500033", "2026-11-26T12:30:00", "email", "I never got my coffee, refund please", "open"],
]

FIRST_NAMES = ["Aarav", "Priya", "Vikram", "Neha", "Rohan", "Kavya", "Arjun", "Sneha", "Karan", "Divya", "Siddharth", "Ananya", "Rahul", "Pooja", "Nikhil", "Isha"]
LAST_INITIALS = list("ABCDEFGHJKLMNPQRSTVWY")
PINCODES = ["560034", "400050", "110017", "380015", "500081", "411001", "700019", "600042"]
CATALOG = [
    ("Cold Brew 6-pack x1", 540),
    ("Hazelnut Cold Brew 6-pack x1", 580),
    ("Beans 250g x1", 399),
    ("Beans 250g x2", 798),
    ("Instant Coffee x1", 249),
    ("Instant Coffee x3", 747),
]
COURIERS = [("Delhivery", "DL"), ("BlueDart", "BD"), ("XpressBees", "XB")]


def generate():
    # Create ~650 unique customers (so many have repeat orders)
    customers = []
    for i in range(650):
        phone = f"98765{10000 + i}"
        name = f"{random.choice(FIRST_NAMES)} {random.choice(LAST_INITIALS)}"
        pin = random.choice(PINCODES)
        customers.append((phone, name, pin))

    orders = list(STARTER_ORDERS)
    for idx in range(996):  # 4 starter + 996 = 1,000 orders total
        order_id = f"DB{10235 + idx}"
        phone, name, pin = random.choice(customers)
        days_ago = random.randint(0, 20)
        created = REF_NOW - timedelta(days=days_ago, hours=random.randint(0, 23), minutes=random.randint(0, 59))

        # Keep status realistic relative to order age (plus a few delayed shipped orders > 7 days)
        if days_ago == 0:
            status = "packed"
        elif days_ago <= 3:
            status = random.choices(["packed", "shipped"], weights=[40, 60])[0]
        elif days_ago <= 7:
            status = random.choices(["shipped", "delivered"], weights=[45, 55])[0]
        else:
            # ~12 older orders intentionally stuck in "shipped" > 7 days to trigger the delay flag
            status = "shipped" if idx < 12 else random.choices(["delivered", "returned"], weights=[90, 10])[0]

        if status == "packed":
            courier, awb = "", ""
        else:
            courier, prefix = random.choice(COURIERS)
            awb = f"{prefix}{884000 + idx}"

        item, total = random.choice(CATALOG)
        orders.append([order_id, phone, name, created.strftime("%Y-%m-%dT%H:%M:%S"), status, courier, awb, pin, item, total])

    # Write orders.csv
    with open("order_tool/orders.csv", "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["order_id", "customer_phone", "customer_name", "created_at", "status", "courier", "awb", "pincode", "items", "total"])
        writer.writerows(orders)

    # Create tickets.csv (starter tickets + extra open/closed tickets, including repeat open tickets)
    tickets = list(STARTER_TICKETS)
    sample_phones = [o[1] for o in orders[4:35]]
    # Give 2 customers multiple open tickets so the ">1 open ticket" flag triggers clearly
    repeat_phones = [sample_phones[0], sample_phones[1]]
    messages = [
        "where is my order??",
        "Tracking link not updating since 3 days",
        "Need invoice and delivery update",
        "Please deliver before weekend",
        "I haven't received my package yet",
    ]
    t_num = 503
    for p in repeat_phones:
        for m in range(2):
            ts = REF_NOW - timedelta(hours=random.randint(1, 36))
            tickets.append([f"T{t_num}", p, ts.strftime("%Y-%m-%dT%H:%M:%S"), random.choice(["whatsapp", "email"]), messages[m], "open"])
            t_num += 1

    for p in sample_phones[2:22]:
        ts = REF_NOW - timedelta(hours=random.randint(1, 72))
        st = random.choices(["open", "closed"], weights=[55, 45])[0]
        tickets.append([f"T{t_num}", p, ts.strftime("%Y-%m-%dT%H:%M:%S"), random.choice(["whatsapp", "email"]), random.choice(messages), st])
        t_num += 1

    with open("order_tool/tickets.csv", "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["ticket_id", "customer_phone", "created_at", "channel", "message", "status"])
        writer.writerows(tickets)

    # Load into SQLite + create B-tree indexes for O(log N) lookup
    db_path = "order_tool/orders.db"
    if os.path.exists(db_path):
        os.remove(db_path)
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()
    cur.execute("""
        CREATE TABLE orders (
            order_id TEXT PRIMARY KEY,
            customer_phone TEXT,
            customer_name TEXT,
            created_at TEXT,
            status TEXT,
            courier TEXT,
            awb TEXT,
            pincode TEXT,
            items TEXT,
            total INTEGER
        )
    """)
    cur.execute("""
        CREATE TABLE tickets (
            ticket_id TEXT PRIMARY KEY,
            customer_phone TEXT,
            created_at TEXT,
            channel TEXT,
            message TEXT,
            status TEXT
        )
    """)
    cur.executemany("INSERT INTO orders VALUES (?,?,?,?,?,?,?,?,?,?)", orders)
    cur.executemany("INSERT INTO tickets VALUES (?,?,?,?,?,?)", tickets)

    # Indexes on search columns (answers the 1 lakh orders scaling question!)
    cur.execute("CREATE INDEX idx_orders_phone ON orders(customer_phone)")
    cur.execute("CREATE INDEX idx_orders_awb ON orders(awb)")
    cur.execute("CREATE INDEX idx_tickets_status ON tickets(status)")
    conn.commit()
    conn.close()
    print(f"Generated {len(orders)} orders and {len(tickets)} tickets -> orders.csv, tickets.csv, orders.db")


if __name__ == "__main__":
    generate()