"""Step 4: business logic. All donation and request rules live here, not in the UI."""
from auth import now
from database import execute, fetch_all, get_conn

NEXT_STATUS = {"accepted": "picked", "picked": "delivered"}


def create_donation(donor_id, food, servings, food_type, cooked_at, best_within,
                    pickup_address, contact_phone):
    """Save the donation and send a request to every registered NGO."""
    if not all(v and str(v).strip() for v in (food, cooked_at, best_within, pickup_address, contact_phone)):
        return False, "Fill in all fields."
    if int(servings) < 1:
        return False, "Servings must be at least 1."

    conn = get_conn()
    try:
        cur = conn.execute(
            "INSERT INTO donations (donor_id, food, servings, food_type, cooked_at, best_within, "
            "pickup_address, contact_phone, created_at) VALUES (?,?,?,?,?,?,?,?,?)",
            (donor_id, food.strip(), int(servings), food_type, cooked_at.strip(),
             best_within.strip(), pickup_address.strip(), contact_phone.strip(), now()),
        )
        donation_id = cur.lastrowid
        ngos = conn.execute("SELECT id FROM users WHERE role = 'ngo'").fetchall()
        for ngo in ngos:
            conn.execute(
                "INSERT INTO requests (donation_id, ngo_id, created_at) VALUES (?,?,?)",
                (donation_id, ngo["id"], now()),
            )
        conn.commit()
    finally:
        conn.close()

    if not ngos:
        return True, "Posted, but no NGO has registered yet. It will wait until one does."
    return True, f"Request sent to {len(ngos)} NGO(s). You will see who accepts."


def donor_donations(donor_id):
    return fetch_all(
        "SELECT d.*, n.name AS ngo_name, n.phone AS ngo_phone "
        "FROM donations d LEFT JOIN users n ON n.id = d.ngo_id "
        "WHERE d.donor_id = ? ORDER BY d.id DESC",
        (donor_id,),
    )


def cancel_donation(donation_id, donor_id):
    conn = get_conn()
    try:
        cur = conn.execute(
            "UPDATE donations SET status = 'cancelled' WHERE id = ? AND donor_id = ? AND status = 'open'",
            (donation_id, donor_id),
        )
        if cur.rowcount == 0:
            return False, "Only open donations can be cancelled."
        conn.execute(
            "UPDATE requests SET status = 'closed', responded_at = ? WHERE donation_id = ? AND status = 'pending'",
            (now(), donation_id),
        )
        conn.commit()
        return True, "Donation cancelled."
    finally:
        conn.close()


def ngo_pending_requests(ngo_id):
    return fetch_all(
        "SELECT r.id AS request_id, d.*, u.name AS donor_name "
        "FROM requests r JOIN donations d ON d.id = r.donation_id JOIN users u ON u.id = d.donor_id "
        "WHERE r.ngo_id = ? AND r.status = 'pending' AND d.status = 'open' ORDER BY d.id DESC",
        (ngo_id,),
    )


def ngo_pickups(ngo_id):
    return fetch_all(
        "SELECT d.*, u.name AS donor_name FROM donations d JOIN users u ON u.id = d.donor_id "
        "WHERE d.ngo_id = ? ORDER BY d.id DESC",
        (ngo_id,),
    )


def accept_request(request_id, ngo_id):
    """First NGO to accept wins. The UPDATE ... WHERE status='open' makes it safe."""
    conn = get_conn()
    try:
        req = conn.execute(
            "SELECT * FROM requests WHERE id = ? AND ngo_id = ? AND status = 'pending'",
            (request_id, ngo_id),
        ).fetchone()
        if not req:
            return False, "This request is no longer available."

        cur = conn.execute(
            "UPDATE donations SET status = 'accepted', ngo_id = ?, accepted_at = ? "
            "WHERE id = ? AND status = 'open'",
            (ngo_id, now(), req["donation_id"]),
        )
        if cur.rowcount == 0:
            conn.execute("UPDATE requests SET status = 'closed', responded_at = ? WHERE id = ?",
                         (now(), request_id))
            conn.commit()
            return False, "Another NGO already accepted this donation."

        conn.execute("UPDATE requests SET status = 'accepted', responded_at = ? WHERE id = ?",
                     (now(), request_id))
        conn.execute(
            "UPDATE requests SET status = 'closed', responded_at = ? "
            "WHERE donation_id = ? AND id != ? AND status = 'pending'",
            (now(), req["donation_id"], request_id),
        )
        conn.commit()
        return True, "Accepted. Please arrange pickup."
    finally:
        conn.close()


def decline_request(request_id, ngo_id):
    execute(
        "UPDATE requests SET status = 'declined', responded_at = ? "
        "WHERE id = ? AND ngo_id = ? AND status = 'pending'",
        (now(), request_id, ngo_id),
    )
    return True, "Request declined."


def advance_status(donation_id, ngo_id):
    """accepted -> picked -> delivered, only by the NGO that accepted it."""
    conn = get_conn()
    try:
        d = conn.execute("SELECT * FROM donations WHERE id = ? AND ngo_id = ?",
                         (donation_id, ngo_id)).fetchone()
        if not d or d["status"] not in NEXT_STATUS:
            return False, "Nothing to update."
        new = NEXT_STATUS[d["status"]]
        conn.execute(
            "UPDATE donations SET status = ?, delivered_at = ? WHERE id = ?",
            (new, now() if new == "delivered" else None, donation_id),
        )
        conn.commit()
        return True, f"Marked as {new}."
    finally:
        conn.close()
