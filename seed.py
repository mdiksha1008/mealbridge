"""Optional: fill the database with demo accounts and donations so the dashboard has data.
Run once:  python seed.py
Logins (password 'demo123'): donor@demo.com, ngo1@demo.com, ngo2@demo.com
"""
import random
from datetime import datetime, timedelta

import services
from auth import register_user
from database import execute, fetch_all, fetch_one, init_db

init_db()
register_user("donor", "Asha Catering", "donor@demo.com", "demo123", "9000000001", "12 Park Street")
register_user("ngo", "Hope Orphanage", "ngo1@demo.com", "demo123", "9000000002", "45 Lake Road")
register_user("ngo", "Annapurna Seva Trust", "ngo2@demo.com", "demo123", "9000000003", "8 Temple Lane")

donor = fetch_one("SELECT id FROM users WHERE email = 'donor@demo.com'")
ngos = [fetch_one("SELECT id FROM users WHERE email = ?", (e,)) for e in ("ngo1@demo.com", "ngo2@demo.com")]

if not fetch_one("SELECT id FROM donations LIMIT 1"):
    foods = ["Veg biryani", "Dal and rice", "Chapati and curry", "Pulao", "Sandwiches"]
    for i in range(12):
        services.create_donation(donor["id"], random.choice(foods), random.randint(10, 60),
                                 random.choice(["Veg", "Veg", "Non-veg", "Mixed"]),
                                 "Yesterday, 8 PM", "4 hours", "12 Park Street", "9000000001")
    for d in fetch_all("SELECT id FROM donations ORDER BY id")[:8]:
        ngo = random.choice(ngos)["id"]
        req = fetch_one("SELECT id FROM requests WHERE donation_id = ? AND ngo_id = ?", (d["id"], ngo))
        services.accept_request(req["id"], ngo)
        services.advance_status(d["id"], ngo)
        if random.random() < 0.7:
            services.advance_status(d["id"], ngo)
    # spread created_at over the last 10 days for nicer charts
    for d in fetch_all("SELECT id FROM donations"):
        when = (datetime.now() - timedelta(days=random.randint(0, 9))).isoformat(timespec="seconds")
        execute("UPDATE donations SET created_at = ? WHERE id = ?", (when, d["id"]))
print("Demo data ready.")
