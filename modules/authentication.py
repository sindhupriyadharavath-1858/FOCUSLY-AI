import streamlit as st
import bcrypt

from database import db


def hash_password(password):
    """Securely hash the user's password."""
    return bcrypt.hashpw(
        password.encode("utf-8"),
        bcrypt.gensalt()
    ).decode("utf-8")


def verify_password(password, hashed_password):
    """Verify the entered password."""
    try:
        return bcrypt.checkpw(
            password.encode("utf-8"),
            hashed_password.encode("utf-8")
        )
    except (ValueError, TypeError):
        return False


def register_user(username, password, display_name):
    """Register a new user."""
    username = username.strip()
    display_name = display_name.strip()

    if not username or not password or not display_name:
        return False, "All fields are required."

    if len(password) < 6:
        return False, "Password must contain at least 6 characters."

    existing_user = db.get_user(username)

    if existing_user:
        return False, "Username already exists."

    password_hash = hash_password(password)

    try:
        db.create_user(
            username=username,
            password_hash=password_hash,
            display_name=display_name
        )
        return True, "Account created successfully."

    except Exception as error:
        return False, f"Registration failed: {error}"


def login_user(username, password):
    """Authenticate an existing user."""
    user = db.get_user(username.strip())

    if not user:
        return False, "User does not exist."

    if not verify_password(password, user["password_hash"]):
        return False, "Incorrect password."

    st.session_state["authenticated"] = True
    st.session_state["user_id"] = user["id"]
    st.session_state["username"] = user["username"]
    st.session_state["display_name"] = user["display_name"]

    return True, "Login successful."


def logout_user():
    """Log out the current user."""
    keys = [
        "authenticated",
        "user_id",
        "username",
        "display_name",
        "active_page",
        "timer_running",
        "timer_started_at"
    ]

    for key in keys:
        st.session_state.pop(key, None)


def is_authenticated():
    """Check whether the user is logged in."""
    return st.session_state.get("authenticated", False)


def get_current_user():
    """Return the current logged-in user."""
    if not is_authenticated():
        return None

    return {
        "id": st.session_state.get("user_id"),
        "username": st.session_state.get("username"),
        "display_name": st.session_state.get("display_name")
    }