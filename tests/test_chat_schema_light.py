from fastapi.testclient import TestClient
from app.main import app

def test_chat_empty_query_400():
    c = TestClient(app)
    r = c.post("/chat", json={"query": "  ", "category": "all"})
    assert r.status_code == 400
