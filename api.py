import sqlite3
import os

from flask import Flask, g, jsonify, request

app = Flask(__name__)

DB_PATH = os.getenv("USERS_DB_PATH", "users.db")


def get_db() -> sqlite3.Connection:
    if "db" not in g:
        g.db = sqlite3.connect(DB_PATH)
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA journal_mode=WAL")
    return g.db


@app.teardown_appcontext
def close_db(_exc: BaseException | None) -> None:
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db() -> None:
    with app.app_context():
        db = get_db()
        db.execute(
            "CREATE TABLE IF NOT EXISTS users "
            "(id INTEGER PRIMARY KEY, name TEXT NOT NULL)"
        )
        db.commit()


@app.route("/users", methods=["POST"])
def add_user():
    body = request.get_json(silent=True)
    if not body or not isinstance(body.get("name"), str) or not body["name"].strip():
        return jsonify({"error": "Field 'name' is required"}), 400

    name = body["name"].strip()
    db = get_db()
    cur = db.execute("INSERT INTO users (name) VALUES (?)", (name,))
    db.commit()

    return jsonify({"id": cur.lastrowid, "name": name}), 201


@app.route("/users/<int:user_id>")
def get_user(user_id: int):
    db = get_db()
    row = db.execute(
        "SELECT id, name FROM users WHERE id = ?", (user_id,)
    ).fetchone()

    if row is None:
        return jsonify({"error": "User not found"}), 404

    return jsonify({"id": row["id"], "name": row["name"]}), 200


init_db()

if __name__ == "__main__":
    app.run(debug=True)
