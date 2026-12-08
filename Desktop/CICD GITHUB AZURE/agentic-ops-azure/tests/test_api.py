from fastapi.testclient import TestClient

from app.api import app

client = TestClient(app)


def test_health():
    assert client.get("/health").json()["status"] == "ok"


def test_chat():
    r = client.post("/chat", json={"question": "¿Cuánto stock hay del SKU-102?"})
    assert r.status_code == 200 and "120" in r.json()["answer"]


def test_validacion():
    assert client.post("/chat", json={"question": "x"}).status_code == 422


def test_health_incluye_revision(monkeypatch):
    # Fuera de Cloud Run no existe K_REVISION: la API responde "local".
    assert client.get("/health").json()["revision"] == "local"
    # En Cloud Run la plataforma inyecta K_REVISION; lo simulamos.
    monkeypatch.setenv("K_REVISION", "agenticops-api-00042-abc")
    assert client.get("/health").json()["revision"] == "agenticops-api-00042-abc"
