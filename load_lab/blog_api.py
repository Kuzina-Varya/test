import random
import time
from threading import Lock

from flask import Flask, jsonify, request

app = Flask(__name__)

posts = [
    {"id": 1, "author": "Admin", "title": "First Post", "content": "Hype Rocks!"},
    {"id": 2, "author": "User1", "title": "Another One", "content": "Totally agree"},
]
next_id = 3
posts_lock = Lock()


@app.get("/posts")
def get_posts():
    with posts_lock:
        snapshot = posts.copy()
    return jsonify(snapshot)


@app.get("/posts/<int:post_id>")
def get_post(post_id):
    with posts_lock:
        post = next((post for post in posts if post["id"] == post_id), None)
    if post is None:
        return jsonify({"error": "Post not found"}), 404

    time.sleep(random.uniform(0.1, 0.3))
    return jsonify(post)


@app.post("/posts")
def create_post():
    global next_id

    payload = request.get_json(silent=True)
    if not isinstance(payload, dict) or "title" not in payload or "author" not in payload:
        return jsonify({"error": "Bad"}), 400

    time.sleep(random.uniform(0.5, 1.5))
    with posts_lock:
        post = {
            "id": next_id,
            "author": payload["author"],
            "title": payload["title"],
            "content": payload.get("content", ""),
        }
        posts.append(post)
        next_id += 1

    return jsonify(post), 201


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000)
