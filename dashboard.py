"""Step 5: analytics dashboard using Streamlit's built-in charts (no extra library)."""
import pandas as pd
import streamlit as st

from database import read_df

GREEN, AMBER = "#2e7d4f", "#f2a900"


def render():
    st.subheader("Impact dashboard")
    df = read_df(
        "SELECT d.*, n.name AS ngo_name FROM donations d LEFT JOIN users n ON n.id = d.ngo_id"
    )
    if df.empty:
        st.info("No donations yet. Charts appear here once food is posted.")
        return

    df["date"] = pd.to_datetime(df["created_at"]).dt.strftime("%Y-%m-%d")
    accepted = df[df["status"].isin(["accepted", "picked", "delivered"])]

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Donations posted", len(df))
    c2.metric("Servings posted", int(df["servings"].sum()))
    c3.metric("Servings accepted", int(accepted["servings"].sum()))
    c4.metric("Delivered", int((df["status"] == "delivered").sum()))

    left, right = st.columns(2)

    left.markdown("**Servings posted per day**")
    daily = df.groupby("date", as_index=False)["servings"].sum()
    left.bar_chart(daily, x="date", y="servings", color=GREEN)

    right.markdown("**Donations by status**")
    status = df["status"].value_counts().reset_index()
    status.columns = ["status", "donations"]
    right.bar_chart(status, x="status", y="donations", color=AMBER)

    left, right = st.columns(2)

    left.markdown("**Servings by food type**")
    types = df.groupby("food_type", as_index=False)["servings"].sum()
    left.bar_chart(types, x="food_type", y="servings", color=AMBER)

    right.markdown("**Servings delivered per NGO**")
    top = (df[df["status"] == "delivered"]
           .groupby("ngo_name", as_index=False)["servings"].sum())
    if top.empty:
        right.info("Top NGOs appear after the first delivery.")
    else:
        right.bar_chart(top, x="ngo_name", y="servings", color=GREEN)
