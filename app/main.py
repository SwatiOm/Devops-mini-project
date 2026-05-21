"""
Quote of the Day API - DevOps mini project sample app.
Instrumented with Prometheus metrics, health, and readiness endpoints.
"""
import random
import time
from flask import Flask, jsonify, Response, g, request
from prometheus_client import (
    Counter, Histogram, generate_latest, CONTENT_TYPE_LATEST
)

app = Flask(__name__)

# ---------- Prometheus Metrics ----------
REQUEST_COUNT = Counter(
    'http_requests_total',
    'Total HTTP requests',
    ['method', 'endpoint', 'status']
)
REQUEST_LATENCY = Histogram(
    'http_request_duration_seconds',
    'HTTP request latency in seconds',
    ['endpoint']
)

# ---------- App Data ----------
QUOTES = [
    "Infrastructure as Code is not optional anymore.",
    "Automate the boring stuff.",
    "If it hurts, do it more often.",
    "You build it, you run it.",
    "Monitoring is not optional.",
    "Shift left, fail fast, learn faster.",
    "The best deploy is a boring deploy.",
    "GitOps is just version-controlled operations.",
    "Trust, but verify with observability.",
    "A pipeline you can't trust is technical debt.",
]

APP_VERSION = "1.0.0"


# ---------- Metric Hooks ----------
@app.before_request
def _start_timer():
    g.start = time.time()


@app.after_request
def _record_metrics(response):
    latency = time.time() - g.start
    REQUEST_LATENCY.labels(endpoint=request.path).observe(latency)
    REQUEST_COUNT.labels(
        method=request.method,
        endpoint=request.path,
        status=response.status_code,
    ).inc()
    return response


# ---------- Routes ----------
@app.route('/')
def home():
    return jsonify({
        "service": "Quote of the Day API",
        "version": APP_VERSION,
        "endpoints": ["/quote", "/health", "/ready", "/metrics"],
    })


@app.route('/quote')
def quote():
    return jsonify({"quote": random.choice(QUOTES)})


@app.route('/health')
def health():
    """Liveness probe - is the app alive?"""
    return jsonify({"status": "healthy"}), 200


@app.route('/ready')
def ready():
    """Readiness probe - is the app ready to serve traffic?"""
    return jsonify({"status": "ready"}), 200


@app.route('/metrics')
def metrics():
    """Prometheus scrape endpoint."""
    return Response(generate_latest(), mimetype=CONTENT_TYPE_LATEST)


if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000)
