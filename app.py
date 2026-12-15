from pathlib import Path

from flask import Flask, jsonify, request

from db import connect

FRONTEND = Path(__file__).resolve().parent.parent / "frontend"
STATUSES = ("publish", "draft", "thrash")
FIELDS = "Id AS id, Title AS title, Content AS content, Category AS category, Status AS status"

app = Flask(__name__, static_folder=str(FRONTEND), static_url_path="")


def query(sql, params=()):
    conn = connect()
    with conn, conn.cursor() as cur:
        cur.execute(sql, params)
        return cur.fetchall(), cur.lastrowid


def validate(data):
    """Kembalikan (data bersih, daftar error)."""
    if not isinstance(data, dict):
        return {}, {"body": "Body harus berupa objek JSON."}
    clean, errors = {}, {}
    # nama field: (panjang minimal, panjang maksimal)
    rules = {"title": (20, 200), "content": (200, None), "category": (3, 100), "status": (1, 100)}
    for field, (low, high) in rules.items():
        value = data.get(field)
        if not isinstance(value, str) or not value.strip():
            errors[field] = f"{field} wajib diisi."
            continue
        value = value.strip()
        if field == "status":
            value = value.lower()
            if value not in STATUSES:
                errors[field] = "status harus salah satu dari: publish, draft, thrash."
        elif len(value) < low:
            errors[field] = f"{field} minimal {low} karakter."
        elif high and len(value) > high:
            errors[field] = f"{field} maksimal {high} karakter."
        clean[field] = value
    if len(clean.get("content", "").encode()) > 65535:
        errors["content"] = "content terlalu panjang."
    return clean, errors


def not_found():
    return jsonify(error="Article tidak ditemukan."), 404


def exists(post_id):
    return bool(query("SELECT Id FROM posts WHERE Id = %s", (post_id,))[0])


@app.get("/")
def index():
    return app.send_static_file("index.html")


@app.post("/article/")
def create_article():
    data, errors = validate(request.get_json(silent=True))
    if errors:
        return jsonify(errors=errors), 400
    query(
        "INSERT INTO posts (Title, Content, Category, Status) VALUES (%s, %s, %s, %s)",
        (data["title"], data["content"], data["category"], data["status"]),
    )
    return jsonify({}), 201


@app.get("/article/<int:limit>/<int:offset>")
def list_articles(limit, offset):
    # ?status=... bersifat opsional, dipakai oleh tab dan halaman preview
    status = request.args.get("status")
    where, params = "", []
    if status:
        where, params = "WHERE Status = %s", [status]
    rows, _ = query(
        f"SELECT {FIELDS} FROM posts {where} ORDER BY Id DESC LIMIT %s OFFSET %s",
        (*params, min(limit, 100), offset),
    )
    return jsonify(list(rows))


@app.get("/article/<int:post_id>")
def get_article(post_id):
    rows, _ = query(f"SELECT {FIELDS} FROM posts WHERE Id = %s", (post_id,))
    return jsonify(rows[0]) if rows else not_found()


@app.route("/article/<int:post_id>", methods=["POST", "PUT", "PATCH"])
def update_article(post_id):
    if not exists(post_id):
        return not_found()
    data, errors = validate(request.get_json(silent=True))
    if errors:
        return jsonify(errors=errors), 400
    query(
        "UPDATE posts SET Title = %s, Content = %s, Category = %s, Status = %s WHERE Id = %s",
        (data["title"], data["content"], data["category"], data["status"], post_id),
    )
    return jsonify({})


@app.delete("/article/<int:post_id>")
def delete_article(post_id):
    if not exists(post_id):
        return not_found()
    query("DELETE FROM posts WHERE Id = %s", (post_id,))
    return jsonify({})


if __name__ == "__main__":
    app.run(port=5000)
