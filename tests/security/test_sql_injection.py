import requests

def test_sql_injection_on_login(base_url):
    payload = {"username":"' OR '1'='1","password":"x"}
    r = requests.post(f"{base_url}/auth/login", json=payload, timeout=5)
    assert r.status_code != 200