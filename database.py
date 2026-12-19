"""Step 2: SQLite connection and table creation."""
import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).parent / "mealbridge.db"


def get_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db():
    """Create the three tables if they do not exist yet."""
    conn = get_conn()
    conn.executescript(
        """
        CREATE TABLE IF NOT EXISTS users (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            role          TEXT NOT NULL CHECK (role IN ('donor', 'ngo')),
            name          TEXT NOT NULL,
            email         TEXT NOT NULL UNIQUE,
            password_hash TEXT NOT NULL,
            phone         TEXT NOT NULL,
            address       TEXT NOT NULL,
            created_at    TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS donations (
            id             INTEGER PRIMARY KEY AUTOINCREMENT,
            donor_id       INTEGER NOT NULL REFERENCES users(id),
            ngo_id         INTEGER REFERENCES users(id),
            food           TEXT NOT NULL,
            servings       INTEGER NOT NULL CHECK (servings > 0),
            food_type      TEXT NOT NULL,
            cooked_at      TEXT NOT NULL,
            best_within    TEXT NOT NULL,
            pickup_address TEXT NOT NULL,
            contact_phone  TEXT NOT NULL,
            status         TEXT NOT NULL DEFAULT 'open'
                CHECK (status IN ('open','accepted','picked','delivered','cancelled')),
            created_at     TEXT NOT NULL,
            accepted_at    TEXT,
            delivered_at   TEXT
        );

        -- One row per (donation, NGO): the request sent to that NGO.
        CREATE TABLE IF NOT EXISTS requests (
            id           INTEGER PRIMARY KEY AUTOINCREMENT,
            donation_id  INTEGER NOT NULL REFERENCES donations(id),
            ngo_id       INTEGER NOT NULL REFERENCES users(id),
            status       TEXT NOT NULL DEFAULT 'pending'
                CHECK (status IN ('pending','accepted','declined','closed')),
            created_at   TEXT NOT NULL,
            responded_at TEXT,
            UNIQUE (donation_id, ngo_id)
        );
        """
    )
    conn.commit()
    conn.close()


def fetch_all(sql, params=()):
    conn = get_conn()
    try:
        return [dict(r) for r in conn.execute(sql, params).fetchall()]
    finally:
        conn.close()


def fetch_one(sql, params=()):
    rows = fetch_all(sql, params)
    return rows[0] if rows else None


def execute(sql, params=()):
    conn = get_conn()
    try:
        cur = conn.execute(sql, params)
        conn.commit()
        return cur.lastrowid
    finally:
        conn.close()


def read_df(sql, params=()):
    """Return a query result as a pandas DataFrame (used by the dashboard)."""
    import pandas as pd

    conn = get_conn()
    try:
        return pd.read_sql_query(sql, conn, params=params)
    finally:
        conn.close()
