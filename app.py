"""Facts Beneath the Crisis: a Flask server for the search API and the built React page."""
import os
import time
from pathlib import Path

from flask import Flask, jsonify, request, send_from_directory

from backend.search import MAX_RESULTS, SearchEngine

DIST = Path(__file__).resolve().parent / "frontend/dist"


def string_list(value):
    return isinstance(value, list) and all(isinstance(v, str) for v in value)


def create_app(engine=None):
    app = Flask(__name__, static_folder=None)
    engine = engine or SearchEngine()

    @app.get("/api/about")
    def about():
        return jsonify(engine.about())

    @app.post("/search")
    def search():
        data = request.get_json(silent=True)
        if not isinstance(data, dict):
            return jsonify(error="Send a JSON object with a query."), 400
        query = data.get("query")
        limit = data.get("limit", 10)
        sources, events = data.get("sources") or [], data.get("events") or []
        if not isinstance(query, str) or not query.strip():
            return jsonify(error="Enter a question or a few words to search for."), 400
        if type(limit) is not int or not 1 <= limit <= MAX_RESULTS:
            return jsonify(error=f"The limit must be a whole number from 1 to {MAX_RESULTS}."), 400
        if not string_list(sources) or not string_list(events):
            return jsonify(error="Sources and events must be lists of names."), 400
        started = time.perf_counter()
        results = engine.search(query.strip(), limit, events, sources)
        return jsonify(results=results, seconds=round(time.perf_counter() - started, 2))

    @app.get("/")
    @app.get("/<path:name>")
    def page(name="index.html"):
        return send_from_directory(DIST, name)

    return app


if __name__ == "__main__":
    server = create_app(SearchEngine())
    server.run(host=os.environ.get("HOST", "127.0.0.1"), port=int(os.environ.get("PORT", 5007)))
