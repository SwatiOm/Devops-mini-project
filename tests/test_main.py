"""Tests for the Quote of the Day API."""
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

import pytest
from app.main import app


@pytest.fixture
def client():
    app.config['TESTING'] = True
    with app.test_client() as client:
        yield client


def test_home(client):
    res = client.get('/')
    assert res.status_code == 200
    assert res.json['service'] == 'Quote of the Day API'
    assert 'version' in res.json
    assert 'endpoints' in res.json


def test_health(client):
    res = client.get('/health')
    assert res.status_code == 200
    assert res.json['status'] == 'healthy'


def test_ready(client):
    res = client.get('/ready')
    assert res.status_code == 200
    assert res.json['status'] == 'ready'


def test_quote(client):
    res = client.get('/quote')
    assert res.status_code == 200
    assert 'quote' in res.json
    assert isinstance(res.json['quote'], str)
    assert len(res.json['quote']) > 0


def test_metrics_endpoint_exposes_prometheus_format(client):
    # Hit a route first so metrics are populated
    client.get('/quote')
    res = client.get('/metrics')
    assert res.status_code == 200
    assert b'http_requests_total' in res.data
    assert b'http_request_duration_seconds' in res.data


def test_404_for_unknown_route(client):
    res = client.get('/does-not-exist')
    assert res.status_code == 404
