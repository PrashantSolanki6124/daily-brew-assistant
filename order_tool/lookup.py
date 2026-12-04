# order_tool/lookup.py
# Internal "Where is my order?" CLI tool for Daily Brew support staff.
import sqlite3
from datetime import datetime

DB_PATH = "order_tool/orders.db"
# Reference date matching the dataset (2026-11-26)
REF_NOW = datetime(2026, 11, 26, 14, 0, 0)


def get_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def suggest_reply(order):
    """Generates a status-aware suggested reply based on the customer's latest order."""
    if not order:
        return "Hi! Could you please share your order ID or registered phone number so our team can check your order right away?"

    name = order["customer_name"].split()[0]
    oid = order["order_id"]
    status = order["status"]
    courier = order["courier"] or "our courier partner"
    awb = order["awb"] or "pending"

    templates = {
        "packed": f"Hi {name}, your Daily Brew order {oid} is packed and ready for dispatch! It will be handed over to our courier partner shortly and you'll receive tracking details soon.",
        "shipped": f"Hi {name}, your order {oid} has been shipped via {courier} (AWB: {awb}). Delivery usually takes 3–7 business days from dispatch.",
        "delivered": f"Hi {name}, our records show order {oid} (AWB: {awb}) was delivered by {courier}. If you haven't received it, please let us know so we can raise an escalation immediately.",
        "returned": f"Hi {name}, order {oid} (AWB: {awb}) was marked as returned to origin by {courier}. Please confirm if you'd prefer a re-shipment or a full refund.",
    }
    return templates.get(status, f"Hi {name}, we are checking the latest status of your order {oid} and will update you shortly.")


def search_orders():
    query = input("\nEnter Phone, Order ID (e.g. DB10231), or AWB (e.g. DL883201): ").strip()
    if not query:
        return

    conn = get_conn()
    # Step 1: Find the customer_phone matching phone, order_id, or awb
    row = conn.execute(
        "SELECT customer_phone FROM orders WHERE customer_phone = ? OR UPPER(order_id) = UPPER(?) OR UPPER(awb) = UPPER(?) LIMIT 1",
        (query, query, query),
    ).fetchone()

    if not row:
        print("No matching order found.")
        conn.close()
        return

    # Step 2: Fetch ALL orders for that customer, newest first
    orders = conn.execute(
        "SELECT * FROM orders WHERE customer_phone = ? ORDER BY created_at DESC",
        (row["customer_phone"],),
    ).fetchall()
    conn.close()

    print(f"\nFound {len(orders)} order(s) for {orders[0]['customer_name']} ({row['customer_phone']}) — newest first:")
    print("-" * 85)
    for o in orders:
        track = f"{o['courier']} ({o['awb']})" if o["awb"] else "Not dispatched yet"
        print(f"{o['order_id']} | {o['created_at']} | {o['status'].upper():9} | {o['items']} (₹{o['total']}) | {track}")
    print("-" * 85)


def handle_open_tickets():
    conn = get_conn()
    tickets = conn.execute("SELECT * FROM tickets WHERE status = 'open' ORDER BY created_at DESC").fetchall()
    if not tickets:
        print("\nNo open tickets!")
        conn.close()
        return

    print(f"\n=== Open Tickets ({len(tickets)}) ===")
    for t in tickets:
        latest = conn.execute(
            "SELECT * FROM orders WHERE customer_phone = ? ORDER BY created_at DESC LIMIT 1",
            (t["customer_phone"],),
        ).fetchone()

        print(f"\nTicket {t['ticket_id']} [{t['channel']}] | Phone: {t['customer_phone']} | {t['created_at']}")
        print(f"Customer msg : \"{t['message']}\"")
        if latest:
            print(f"Latest order : {latest['order_id']} ({latest['status'].upper()}) — {latest['items']} on {latest['created_at']}")
        else:
            print("Latest order : None found")

        draft = suggest_reply(latest)
        print(f"Suggested    : {draft}")

        choice = input("Action — [Enter]=skip, [e]=edit & send, [s]=send as-is: ").strip().lower()
        if choice in ("e", "s"):
            final_reply = input("Type edited reply: ").strip() if choice == "e" else draft
            if not final_reply:
                final_reply = draft
            conn.execute("UPDATE tickets SET status = 'closed' WHERE ticket_id = ?", (t["ticket_id"],))
            conn.commit()
            print(f"-> Sent reply & closed {t['ticket_id']}: \"{final_reply}\"")

    conn.close()


def show_flags():
    conn = get_conn()
    print("\n=== FLAG 1: Shipped > 7 days ago and NOT delivered ===")
    shipped = conn.execute("SELECT * FROM orders WHERE status = 'shipped' ORDER BY created_at ASC").fetchall()
    delayed = []
    for o in shipped:
        created = datetime.strptime(o["created_at"], "%Y-%m-%dT%H:%M:%S")
        age_days = (REF_NOW - created).days
        if age_days > 7:
            delayed.append((age_days, o))

    if not delayed:
        print("None.")
    else:
        for age, o in delayed:
            print(f"  [DELAY {age}d] {o['order_id']} | {o['customer_name']} ({o['customer_phone']}) | {o['courier']} {o['awb']} | Shipped {o['created_at']}")

    print("\n=== FLAG 2: Customers with > 1 open ticket ===")
    repeat = conn.execute("""
        SELECT customer_phone, COUNT(*) AS open_count
        FROM tickets
        WHERE status = 'open'
        GROUP BY customer_phone
        HAVING open_count > 1
    """).fetchall()

    if not repeat:
        print("None.")
    else:
        for r in repeat:
            print(f"  [REPEAT TICKETS: {r['open_count']}] Phone: {r['customer_phone']}")
    conn.close()


def main():
    while True:
        print("\n=== Daily Brew Order Lookup Tool ===")
        print("1. Search customer orders (by Phone / Order ID / AWB)")
        print("2. View open tickets & edit/send suggested replies")
        print("3. View attention flags (delayed >7d, repeat open tickets)")
        print("4. Exit")
        choice = input("Choose (1-4): ").strip()
        if choice == "1":
            search_orders()
        elif choice == "2":
            handle_open_tickets()
        elif choice == "3":
            show_flags()
        elif choice == "4":
            break


if __name__ == "__main__":
    main()