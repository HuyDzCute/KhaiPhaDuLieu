from __future__ import annotations

import os
from typing import Any

from flask import jsonify, redirect, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash

SESSION_USER_KEY = "user"

DEMO_USERS: dict[str, dict[str, Any]] = {
    "huy": {
        "password_hash": generate_password_hash("123456"),
        "display_name": "Bùi Đức Huy",
        "role": "student",
        "role_label": "Học sinh",
        "class_name": "12DHTH17",
        "email": "huy.student@demo.local",
    },
    "giaovien": {
        "password_hash": generate_password_hash("123456"),
        "display_name": "Nguyễn Thị Lan",
        "role": "teacher",
        "role_label": "Giáo viên",
        "class_name": "12DHTH17",
        "email": "lan.teacher@demo.local",
    },
    "admin": {
        "password_hash": generate_password_hash("admin123"),
        "display_name": "Quản trị viên",
        "role": "admin",
        "role_label": "Quản trị",
        "class_name": "—",
        "email": "admin@demo.local",
    },
}

PUBLIC_ENDPOINTS = frozenset(
    {
        "login_page",
        "auth_login",
        "auth_logout",
        "health",
        "static",
    }
)


def app_secret_key() -> str:
    env_key = os.environ.get("FLASK_SECRET_KEY")
    if env_key:
        return env_key
    import secrets
    return secrets.token_hex(32)


def authenticate(username: str, password: str) -> dict[str, Any] | None:
    user_id = username.strip().lower()
    record = DEMO_USERS.get(user_id)
    if not record or not check_password_hash(record["password_hash"], password):
        return None
    return user_profile(user_id)


def user_profile(user_id: str) -> dict[str, Any]:
    record = DEMO_USERS[user_id]
    return {
        "username": user_id,
        "display_name": record["display_name"],
        "role": record["role"],
        "role_label": record["role_label"],
        "class_name": record["class_name"],
        "email": record["email"],
    }


def current_user() -> dict[str, Any] | None:
    user_id = session.get(SESSION_USER_KEY)
    if not user_id or user_id not in DEMO_USERS:
        return None
    return user_profile(user_id)


def login_user(user_id: str, remember: bool = False) -> None:
    session[SESSION_USER_KEY] = user_id
    session.permanent = remember


def logout_user() -> None:
    session.pop(SESSION_USER_KEY, None)


def demo_accounts_public() -> list[dict[str, str]]:
    return [
        {"username": uid, "password_hint": _demo_password_hint(uid), "role_label": data["role_label"]}
        for uid, data in DEMO_USERS.items()
    ]


def _demo_password_hint(user_id: str) -> str:
    if user_id == "admin":
        return "admin123"
    return "123456"


def register_auth_hooks(app) -> None:
    @app.before_request
    def require_login():
        if request.endpoint in PUBLIC_ENDPOINTS:
            return None
        if request.endpoint is None:
            return None
        if current_user() is not None:
            return None

        if request.path.startswith("/api/"):
            return jsonify({"error": "Vui lòng đăng nhập.", "redirect": "/login"}), 401
        next_url = request.full_path if request.query_string else request.path
        if next_url.endswith("?"):
            next_url = next_url[:-1]
        return redirect(url_for("login_page", next=next_url))
