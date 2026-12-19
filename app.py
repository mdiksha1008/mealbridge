"""Step 6: the Streamlit interface. Run with:  streamlit run app.py"""
import streamlit as st

import dashboard
import services
from auth import login_user, register_user
from database import init_db

st.set_page_config(page_title="MealBridge", page_icon="🌉", layout="wide")
init_db()

STATUS_LABEL = {
    "open": "Waiting for an NGO",
    "accepted": "Accepted, awaiting pickup",
    "picked": "Picked up",
    "delivered": "Delivered",
    "cancelled": "Cancelled",
}
STATUS_ICON = {"open": "🟠", "accepted": "🟢", "picked": "🚚", "delivered": "✅", "cancelled": "⚪"}

if "user" not in st.session_state:
    st.session_state.user = None


def flash(ok, msg):
    (st.success if ok else st.error)(msg)


def donation_card(d, show_ngo=True):
    with st.container(border=True):
        st.markdown(f"**{d['food']}**  \n{STATUS_ICON[d['status']]} {STATUS_LABEL[d['status']]}")
        st.caption(
            f"{d['servings']} servings · {d['food_type']} · Cooked {d['cooked_at']} · "
            f"Best within {d['best_within']}"
        )
        st.caption(f"Pickup: {d['pickup_address']} · Contact: {d['contact_phone']}")
        if show_ngo and d.get("ngo_name"):
            st.caption(f"Accepted by {d['ngo_name']} ({d.get('ngo_phone', '')})")


# ---------------------------------------------------------------- logged out
def logged_out_view():
    st.title("🌉 MealBridge")
    st.write("Leftover food from your party can feed someone tonight. "
             "Post what is left, an NGO accepts, and it gets delivered while it is fresh.")
    role_label = st.sidebar.radio("I am a", ["Donor", "NGO / orphanage"])
    role = "donor" if role_label == "Donor" else "ngo"
    mode = st.sidebar.radio("Account", ["Log in", "Sign up"], horizontal=True, label_visibility="collapsed")

    with st.sidebar.form("auth"):
        if mode == "Sign up":
            name = st.text_input("Organisation name" if role == "ngo" else "Name or business")
            phone = st.text_input("Phone")
            address = st.text_input("Address")
        email = st.text_input("Email")
        password = st.text_input("Password", type="password")
        go = st.form_submit_button(mode)

    if go:
        if mode == "Sign up":
            ok, msg = register_user(role, name, email, password, phone, address)
            flash(ok, msg)
        else:
            user = login_user(role, email, password)
            if user:
                st.session_state.user = user
                st.rerun()
            else:
                st.sidebar.error("Wrong email, password, or account type.")
    dashboard.render()


# ---------------------------------------------------------------- donor pages
def donor_post(user):
    st.header("Post leftover food")
    with st.form("post_food", clear_on_submit=True):
        food = st.text_input("What food is it?", placeholder="Paneer curry, rice, rotis")
        c1, c2 = st.columns(2)
        servings = c1.number_input("Servings", min_value=1, value=10, step=1)
        food_type = c2.selectbox("Type", ["Veg", "Non-veg", "Mixed"])
        c3, c4 = st.columns(2)
        cooked_at = c3.text_input("Cooked at", placeholder="Today, 7 PM")
        best_within = c4.text_input("Best eaten within", placeholder="4 hours")
        pickup = st.text_input("Pickup address", value=user["address"])
        phone = st.text_input("Contact phone", value=user["phone"])
        sent = st.form_submit_button("Send to NGOs", type="primary")
    if sent:
        ok, msg = services.create_donation(user["id"], food, servings, food_type, cooked_at,
                                           best_within, pickup, phone)
        flash(ok, msg)


def donor_my_donations(user):
    st.header("Your donations")
    rows = services.donor_donations(user["id"])
    if not rows:
        st.info("Nothing posted yet. Use Post food to send your first request.")
    for d in rows:
        donation_card(d)
        if d["status"] == "open" and st.button("Cancel", key=f"cancel_{d['id']}"):
            ok, msg = services.cancel_donation(d["id"], user["id"])
            flash(ok, msg)
            st.rerun()


# ---------------------------------------------------------------- NGO pages
def ngo_requests(user):
    st.header("Food requests for you")
    rows = services.ngo_pending_requests(user["id"])
    if not rows:
        st.info("No open requests right now. Refresh the page to check for new ones.")
    for r in rows:
        donation_card(r, show_ngo=False)
        st.caption(f"From {r['donor_name']}")
        a, b, _ = st.columns([1, 1, 6])
        if a.button("Accept", key=f"acc_{r['request_id']}", type="primary"):
            ok, msg = services.accept_request(r["request_id"], user["id"])
            flash(ok, msg)
            st.rerun()
        if b.button("Decline", key=f"dec_{r['request_id']}"):
            services.decline_request(r["request_id"], user["id"])
            st.rerun()


def ngo_pickups(user):
    st.header("Your pickups")
    rows = services.ngo_pickups(user["id"])
    if not rows:
        st.info("You have not accepted any donation yet.")
    for d in rows:
        donation_card(d, show_ngo=False)
        st.caption(f"From {d['donor_name']}")
        nxt = {"accepted": "Mark picked up", "picked": "Mark delivered"}.get(d["status"])
        if nxt and st.button(nxt, key=f"adv_{d['id']}"):
            ok, msg = services.advance_status(d["id"], user["id"])
            flash(ok, msg)
            st.rerun()


# ---------------------------------------------------------------- logged in
def logged_in_view(user):
    st.sidebar.write(f"**{user['name']}**  \n{'NGO' if user['role'] == 'ngo' else 'Donor'}")
    if user["role"] == "donor":
        pages = {"Post food": donor_post, "My donations": donor_my_donations}
    else:
        pages = {"Requests": ngo_requests, "My pickups": ngo_pickups}
    pages["Impact dashboard"] = lambda u: dashboard.render()

    choice = st.sidebar.radio("Menu", list(pages))
    if st.sidebar.button("Log out"):
        st.session_state.user = None
        st.rerun()
    pages[choice](user)


if st.session_state.user:
    logged_in_view(st.session_state.user)
else:
    logged_out_view()
