import os
import time
import requests
import pytest
from jsonschema import validate

API_BASE = os.environ.get('API_BASE_URL', 'http://api:5000')

@pytest.fixture(scope='session')
def base_url():
    return API_BASE

@pytest.fixture(scope='session')
def admin_token(base_url):
    cred = {"username":"admin","password":"admin123"}
    # try login
    try:
        r = requests.post(f"{base_url}/auth/login", json=cred, timeout=5)
    except Exception:
        time.sleep(2)
        r = requests.post(f"{base_url}/auth/login", json=cred, timeout=5)
    if r.status_code == 200:
        return r.json().get('access_token')
    # register
    requests.post(f"{base_url}/auth/register", json=cred, timeout=5)
    r = requests.post(f"{base_url}/auth/login", json=cred, timeout=5)
    return r.json().get('access_token')

@pytest.fixture
def headers(admin_token):
    return {"Authorization": f"Bearer {admin_token}", "Content-Type":"application/json"}

def assert_response_time(resp, ms=500):
    elapsed_ms = resp.elapsed.total_seconds() * 1000
    assert elapsed_ms <= ms, f"Response time {elapsed_ms:.1f}ms > SLA {ms}ms"
