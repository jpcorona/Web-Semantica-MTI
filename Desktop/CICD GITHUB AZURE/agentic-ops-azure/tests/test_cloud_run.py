"""Pruebas de la preparación para Cloud Run (sin nube: todo local y gratis)."""
import json
from pathlib import Path

from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parents[1]


def test_dockerfile_usa_puerto_de_cloud_run():
    text = (ROOT / "Dockerfile").read_text()
    assert "--port ${PORT}" in text and "--host 0.0.0.0" in text
    assert "USER appuser" in text


def test_dockerignore_excluye_secretos():
    ignored = (ROOT / ".dockerignore").read_text().splitlines()
    assert ".env" in ignored and ".venv/" in ignored


def test_log_estructurado_sin_texto_y_con_trace(monkeypatch, capsys):
    monkeypatch.setenv("LOG_TO_STDOUT", "1")
    monkeypatch.setenv("GOOGLE_CLOUD_PROJECT", "proyecto-demo")
    from app.api import app
    r = TestClient(app).post(
        "/chat", json={"question": "Mi correo es ana@example.com, ¿horario de bodega?"},
        headers={"X-Cloud-Trace-Context": "abc123def456/1;o=1"})
    assert r.status_code == 200
    lines = [l for l in capsys.readouterr().out.splitlines() if l.startswith("{")]
    entry = json.loads(lines[-1])
    assert entry["agent_trace_id"] == r.json()["trace_id"]
    assert entry["logging.googleapis.com/trace"] == "projects/proyecto-demo/traces/abc123def456"
    raw = json.dumps(entry, ensure_ascii=False)
    assert "ana@example.com" not in raw and "bodega" not in raw  # ni PII ni la pregunta


def test_sin_log_stdout_por_defecto(capsys):
    from app.api import app
    TestClient(app).post("/chat", json={"question": "¿Horario de la bodega?"})
    assert "agent_request" not in capsys.readouterr().out
