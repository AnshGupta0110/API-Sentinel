import os
import time
import requests
import pytest
from jsonschema import validate

API_BASE = os.environ.get('API_BASE_URL', 'http://api:5000')

# ----------------------- Fixtures -----------------------
@pytest.fixture(scope='session')
def base_url():
    return API_BASE

@pytest.fixture(scope='session')
def admin_token(base_url):
    """Login as admin, or register if not exists."""
    cred = {"username":"admin","password":"admin123"}
    # try login with retries
    for _ in range(2):
        try:
            r = requests.post(f"{base_url}/auth/login", json=cred, timeout=5)
            if r.status_code == 200:
                return r.json().get('access_token')
        except requests.exceptions.RequestException:
            time.sleep(2)
    # register if login failed
    requests.post(f"{base_url}/auth/register", json=cred, timeout=5)
    r = requests.post(f"{base_url}/auth/login", json=cred, timeout=5)
    return r.json().get('access_token')

@pytest.fixture
def headers(admin_token):
    return {"Authorization": f"Bearer {admin_token}", "Content-Type":"application/json"}

# ----------------------- Helpers -----------------------
def assert_response_time(resp, ms=500):
    elapsed_ms = resp.elapsed.total_seconds() * 1000
    assert elapsed_ms <= ms, f"Response time {elapsed_ms:.1f}ms > SLA {ms}ms"

# ----------------------- Tests -----------------------
def test_order_reduces_stock(base_url, headers):
    """Create a product, place an order, check stock reduction."""

    # create product
    r = requests.post(
        f"{base_url}/products",
        json={"name":"OrderProd","price":5.0,"stock":3},
        headers=headers,
        timeout=5
    )
    assert r.status_code == 201, f"Failed to create product: {r.text}"
    assert_response_time(r)
    product_id = r.json().get("id")

    # place an order
    order_data = {"product_id": product_id, "quantity": 2}
    r_order = requests.post(
        f"{base_url}/orders",
        json=order_data,
        headers=headers,
        timeout=5
    )
    assert r_order.status_code == 201, f"Failed to place order: {r_order.text}"
    assert_response_time(r_order)

    # check stock reduced
    r_get = requests.get(f"{base_url}/products/{product_id}", headers=headers, timeout=5)
    assert r_get.status_code == 200, f"Failed to get product: {r_get.text}"
    assert_response_time(r_get)
    assert r_get.json()["stock"] == 1, f"Stock not reduced correctly: {r_get.json()['stock']}"

def test_admin_login_success(base_url, admin_token):
    """Verify admin login token exists."""
    assert admin_token is not None

def test_product_creation_response_schema(base_url, headers):
    """Optional: check JSON schema of product creation response."""
    r = requests.post(
        f"{base_url}/products",
        json={"name":"SchemaProd","price":10.0,"stock":5},
        headers=headers,
        timeout=5
    )
    schema = {
        "type": "object",
        "properties": {
            "id": {"type": "integer"},
            "name": {"type": "string"},
            "price": {"type": "number"},
            "stock": {"type": "integer"}
        },
        "required": ["id", "name", "price", "stock"]
    }
    validate(instance=r.json(), schema=schema)
