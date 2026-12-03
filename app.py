"""Web interface and REST API."""
import argparse
import os

from flask import Flask, jsonify, render_template, request

from src.service import PhishingService


def create_app(service=None, peers=None):
    app = Flask(__name__)
    app.config["MAX_CONTENT_LENGTH"] = 16 * 1024
    service = service or PhishingService()
    peers = peers or []

    def url_from_json():
        body = request.get_json(silent=True)
        if not isinstance(body, dict) or not isinstance(body.get("url"), str):
            raise ValueError('Send JSON like {"url": "https://example.com"}')
        return body["url"]

    @app.errorhandler(ValueError)
    def bad_request(exc):
        return jsonify(error=str(exc)), 400

    @app.errorhandler(RuntimeError)
    def ledger_error(exc):
        return jsonify(error=str(exc)), 409

    @app.get("/")
    def home():
        return render_template("index.html")

    @app.post("/api/scan")
    def scan():
        return jsonify(service.scan(url_from_json()))

    @app.post("/api/report")
    def report():
        block = service.report(url_from_json())
        return jsonify(message="Report recorded", block_index=block["index"], block_hash=block["hash"])

    @app.get("/api/chain")
    def chain():
        return jsonify(length=len(service.ledger.chain), chain=service.ledger.chain)

    @app.get("/api/validate")
    def validate():
        ok, message = service.ledger.validate()
        return jsonify(valid=ok, message=message)

    @app.post("/api/sync")
    def sync():
        # JSON content type is required so other websites cannot trigger this.
        if not request.is_json:
            raise ValueError("Content-Type must be application/json")
        return jsonify(peers=service.ledger.sync(peers), length=len(service.ledger.chain))

    return app


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=5000)
    args = parser.parse_args()
    peer_list = [p.strip() for p in os.environ.get("PEERS", "").split(",") if p.strip()]
    try:
        application = create_app(peers=peer_list)
    except FileNotFoundError as exc:
        raise SystemExit(str(exc))
    # Listens on this computer only.
    application.run(host="127.0.0.1", port=args.port)
