from fastapi.testclient import TestClient

from backend.app.main import app

client = TestClient(app)


def test_missing_url_returns_422():
    r = client.post("/api/audits", json={})
    assert r.status_code == 422 and r.json()["error"]["code"] == "missing_url"


def test_invalid_url_returns_400():
    r = client.post("/api/audits", json={"url": "ftp://example.com"})
    assert r.status_code == 400 and r.json()["error"]["code"] == "invalid_url"


def test_unsafe_url_returns_400():
    r = client.post("/api/audit", json={"url": "http://localhost:8000/admin"})
    assert r.status_code == 400 and r.json()["error"]["code"] == "unsafe_url"


def test_out_of_range_page_limit_rejected():
    r = client.post("/api/audits", json={"url": "https://cal.com", "max_pages": 5000})
    assert r.status_code == 422


def test_full_audit_returns_structured_json(api_mode):
    r = client.post("/api/audit", json={"url": "https://acme-shop.com"})
    assert r.status_code == 200, r.text
    a = r.json()
    assert set(a["metrics"]) == {"title_meta", "broken_links", "performance", "alt_text", "headings"}
    assert 0 <= a["score"]["overall"] <= 100
    assert a["crawl"]["analysed"] == 3
    broken = [i for i in a["issues"] if i["type"] == "broken_link"]
    assert len(broken) == 1 and broken[0]["measured"] == "404" and broken[0]["evidence"]
    assert all(i["severity"] in ("critical", "high", "medium", "low") and i["recommendation"] for i in a["issues"])
    assert a["projection"]["projected"]["overall"] >= a["score"]["overall"]
    assert [b["key"] for b in a["action_plan"]["buckets"]] == ["immediately", "this_week", "plan"]
    # stored in history, projection endpoint works on the saved audit
    assert client.get("/api/audits").json()["audits"][0]["id"] == a["id"]
    p = client.post(f"/api/audits/{a['id']}/projection", json={"issue_ids": [broken[0]["id"]]}).json()
    assert p["projected"]["metrics"]["broken_links"]["score"] == 100


def test_unknown_audit_returns_404():
    assert client.get("/api/audits/doesnotexist").status_code == 404
