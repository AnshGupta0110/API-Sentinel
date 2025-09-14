import requests

def test_order_reduces_stock(base_url, headers):
    # create product
    r = requests.post(f"{base_url}/products", json={"name":"OrderProd","price":5.0,"stock":3}, headers=headers, timeout=5)
    assert r.status_code == 201
    pid = r.json()['id']

    # place order
    payload = {"items":[{"product_id":pid,"qty":2}]}
    r = requests.post(f"{base_url}/orders", json=payload, headers=headers, timeout=5)
    assert r.status_code == 201
    data = r.json()
    assert data['total'] == 10.0

    # check stock reduced
    r = requests.get(f"{base_url}/products", timeout=5)
    prod = next((p for p in r.json() if p['id']==pid), None)
    assert prod['stock'] == 1