from fastapi.testclient import TestClient
from app.main import app

def test_root_static_ok():
    c = TestClient(app)
    r = c.get("/")
    assert r.status_code == 200
    assert "企业研发知识助手 Demo" in r.text

def test_metrics_unknown_key_400():
    c = TestClient(app)
    r = c.get("/metrics", params={"metric_key": "nope"})
    assert r.status_code == 400

def test_open_citation_404_for_missing():
    c = TestClient(app)
    r = c.get("/citations/open", params={"doc_id": "x", "chunk_id": "y"})
    assert r.status_code == 404
