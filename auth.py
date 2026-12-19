"""Step 3: registration, login and password hashing (standard library only)."""
import hashlib
import hmac
import os
import sqlite3
from datetime import datetime

from database import execute, fetch_one


def now():
    return datetime.now().isoformat(timespec="seconds")


def hash_password(password: str) -> str:
    salt = os.urandom(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, 200_000)
    return f"{salt.hex()}${digest.hex()}"


def verify_password(password: str, stored: str) -> bool:
    salt_hex, digest_hex = stored.split("$")
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), bytes.fromhex(salt_hex), 200_000)
    return hmac.compare_digest(digest.hex(), digest_hex)


def register_user(role, name, email, password, phone, address):
    """Return (ok, message)."""
    if role not in ("donor", "ngo"):
        return False, "Choose donor or NGO."
    if not all(v and v.strip() for v in (name, email, password, phone, address)):
        return False, "Fill in all fields."
    if len(password) < 6:
        return False, "Password must be at least 6 characters."
    try:
        execute(
            "INSERT INTO users (role, name, email, password_hash, phone, address, created_at) "
            "VALUES (?, ?, ?, ?, ?, ?, ?)",
            (role, name.strip(), email.strip().lower(), hash_password(password),
             phone.strip(), address.strip(), now()),
        )
    except sqlite3.IntegrityError:
        return False, "That email is already registered. Log in instead."
    return True, "Account created. You can log in now."


def login_user(role, email, password):
    """Return the user dict, or None if the details are wrong."""
    user = fetch_one("SELECT * FROM users WHERE email = ?", (email.strip().lower(),))
    if user and user["role"] == role and verify_password(password, user["password_hash"]):
        user.pop("password_hash")
        return user
    return None
