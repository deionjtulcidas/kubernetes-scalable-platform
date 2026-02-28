from flask import Flask, jsonify, request
import os
import time
import logging
import signal
import sys
from prometheus_client import Counter, Histogram, generate_latest, CONTENT_TYPE_LATEST
import os

app = Flask(__name__)

LOG_LEVEL = os.environ.get("LOG_LEVEL", "INFO").upper()
LOAD_DURATION = int(os.environ.get("LOAD_DURATION", 3))

logging.basicConfig(
    level=getattr(logging, LOG_LEVEL, logging.INFO),
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s"
)

logger = logging.getLogger(__name__)

REQUEST_COUNT = Counter(
    "app_requests_total",
    "Total HTTP Requests",
    ["method", "endpoint", "http_status"]
)

REQUEST_LATENCY = Histogram(
    "app_request_latency_seconds",
    "Request latency in seconds",
    ["endpoint"]
)

@app.before_request
def start_timer():
    request.start_time = time.time()


@app.after_request
def record_metrics(response):
    if request.path != "/metrics":
        if hasattr(request, "start_time"):
            latency = time.time() - request.start_time
            REQUEST_LATENCY.labels(endpoint=request.path).observe(latency)

        REQUEST_COUNT.labels(
            method=request.method,
            endpoint=request.path,
            http_status=response.status_code
        ).inc()

    return response

@app.route("/health")
def health():
    logger.info("Health endpoint hit")
    return jsonify({"status": "OK"}), 200


@app.route("/users")
def users():
    logger.info("Users endpoint hit")
    return jsonify([
        {"id": 1, "name": "Alice"},
        {"id": 2, "name": "Bob"}
    ]), 200


@app.route("/load")
def load():
    total = 0
    for i in range(20_000_000):
        total += i
    return {"status": "loaded"}


@app.route("/live")
def live():
    return jsonify({"status": "alive"}), 200

@app.route("/ready")
def ready():
    maintenance = os.environ.get("MAINTENANCE_MODE", "false")

    if maintenance.lower() == "true":
        return {"status": "maintenance"}, 503

    return {"status": "ready"}, 200


@app.route("/metrics")
def metrics():
    return generate_latest(), 200, {"Content-Type": CONTENT_TYPE_LATEST}

def handle_shutdown(signal_number, frame):
    logger.info("Received SIGTERM. Shutting down gracefully...")
    sys.exit(0)


signal.signal(signal.SIGTERM, handle_shutdown)