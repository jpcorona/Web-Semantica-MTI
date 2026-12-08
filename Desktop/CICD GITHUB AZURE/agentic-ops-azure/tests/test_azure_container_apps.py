"""Pruebas de compatibilidad y metadatos para Azure Container Apps."""
import json
from pathlib import Path

from fastapi.testclient import TestClient

from app.api import app
from app import cloud

ROOT = Path(__file__).resolve().parents[1]
client = TestClient(app)


def test_health_usa_revision_de_azure_container_apps(monkeypatch):
    monkeypatch.delenv("K_REVISION", raising=False)
    monkeypatch.setenv("CONTAINER_APP_REVISION", "agenticops-api--abc123")
    assert client.get("/health").json()["revision"] == "agenticops-api--abc123"


def test_platform_identifica_azure_container_apps(monkeypatch):
    monkeypatch.setenv("CONTAINER_APP_NAME", "agenticops-api")
    monkeypatch.setenv("CONTAINER_APP_REVISION", "agenticops-api--abc123")
    assert cloud.platform() == "azure-container-apps"
    assert cloud.app_name() == "agenticops-api"
    assert cloud.revision() == "agenticops-api--abc123"
    assert client.get("/health").json()["platform"] == "azure-container-apps"


def test_log_estructurado_incluye_metadata_azure_sin_pregunta(monkeypatch, capsys):
    monkeypatch.setenv("LOG_TO_STDOUT", "1")
    monkeypatch.setenv("CONTAINER_APP_NAME", "agenticops-api")
    monkeypatch.setenv("CONTAINER_APP_REVISION", "agenticops-api--rev01")
    monkeypatch.setenv("CONTAINER_APP_HOSTNAME", "api.internal.example")
    monkeypatch.setenv("APP_VERSION", "abc1234")
    monkeypatch.delenv("GOOGLE_CLOUD_PROJECT", raising=False)

    response = client.post(
        "/chat",
        json={"question": "Mi correo es ana@example.com, ¿horario de bodega?"},
        headers={"traceparent": "00-0123456789abcdef0123456789abcdef-0123456789abcdef-01"},
    )
    assert response.status_code == 200

    lines = [line for line in capsys.readouterr().out.splitlines() if line.startswith("{")]
    entry = json.loads(lines[-1])
    assert entry["platform"] == "azure-container-apps"
    assert entry["container_app_name"] == "agenticops-api"
    assert entry["revision"] == "agenticops-api--rev01"
    assert entry["app_version"] == "abc1234"
    assert entry["trace_id"] == "0123456789abcdef0123456789abcdef"
    serialized = json.dumps(entry, ensure_ascii=False)
    assert "ana@example.com" not in serialized
    assert "horario de bodega" not in serialized


def test_dockerfile_backend_acepta_version_de_imagen():
    dockerfile = (ROOT / "Dockerfile").read_text(encoding="utf-8")
    assert "ARG APP_VERSION=local" in dockerfile
    assert "ENV APP_VERSION=${APP_VERSION}" in dockerfile


def test_workflow_ci_cd_usa_oidc_y_actualiza_las_dos_apps():
    workflow = (ROOT / ".github/workflows/ci.yml").read_text(encoding="utf-8")
    assert "id-token: write" in workflow
    assert "azure/login@v3" in workflow
    assert "az containerapp update" in workflow
    assert "--container-name agenticops-api" in workflow
    assert "--container-name agenticops-frontend" in workflow
    assert 'echo "Esperando revisión de $app_name ($attempt/30)..." >&2' in workflow
    assert "API_CONTAINER_APP" in workflow
    assert "WEB_CONTAINER_APP" in workflow
    assert "GITHUB_SHA" in workflow
