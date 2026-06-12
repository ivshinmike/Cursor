import sqlite3
import hashlib
import json
import os
import threading
from collections import deque
from typing import Optional

DB_PATH = os.getenv("USERS_DB_PATH", "users.db")

_active_users_lock = threading.Lock()
_active_users: deque[int] = deque(maxlen=5)


def _get_connection() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.execute("PRAGMA journal_mode=WAL")
    return conn


def add_user(name: str, tags: Optional[list[str]] = None) -> int:
    """Добавляет пользователя в БД и возвращает его id."""
    if tags is None:
        tags = []
    tags = [*tags, "new"]

    with _get_connection() as conn:
        cur = conn.execute(
            "INSERT INTO users (name, tags) VALUES (?, ?)",
            (name, json.dumps(tags)),
        )
        return cur.lastrowid


def hash_password(password: str) -> str:
    salt = os.urandom(16)
    dk = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, iterations=300_000)
    return salt.hex() + ":" + dk.hex()


def verify_password(password: str, stored: str) -> bool:
    salt_hex, dk_hex = stored.split(":", 1)
    salt = bytes.fromhex(salt_hex)
    dk = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, iterations=300_000)
    return dk.hex() == dk_hex


def store_password(user_id: int, password: str) -> None:
    """Сохраняет хеш пароля в БД (таблица passwords)."""
    hashed = hash_password(password)
    with _get_connection() as conn:
        conn.execute(
            "INSERT OR REPLACE INTO passwords (user_id, hash) VALUES (?, ?)",
            (user_id, hashed),
        )


def get_user_by_name(name: str) -> Optional[dict]:
    """Возвращает словарь пользователя или None."""
    with _get_connection() as conn:
        row = conn.execute(
            "SELECT id, name, tags FROM users WHERE name = ?",
            (name,),
        ).fetchone()

    if row is None:
        return None

    uid, uname, tags_json = row
    return {"id": uid, "name": uname, "tags": json.loads(tags_json)}


def set_active(user_id: int) -> None:
    """Потокобезопасно помечает пользователя активным (хранится до 5 последних)."""
    with _active_users_lock:
        if user_id not in _active_users:
            _active_users.append(user_id)


def get_active_users() -> list[int]:
    with _active_users_lock:
        return list(_active_users)
