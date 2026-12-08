"""Metadata de plataforma y logs estructurados para AgenticOps.

Soporta ejecuciones locales, Azure Container Apps y compatibilidad heredada
con Google Cloud Run. No registra preguntas, respuestas ni argumentos de herramientas.
"""
from __future__ import annotations

import json
import os
import sys
from contextvars import ContextVar

_cloud_trace: ContextVar[str | None] = ContextVar("cloud_trace", default=None)


def app_version() -> str:
    """Versión de la aplicación; en CI/CD se inyecta el SHA de Git."""
    return os.getenv("APP_VERSION", "1.0.0")


def platform() -> str:
    """Identifica la plataforma de ejecución sin requerir SDKs de nube."""
    if os.getenv("CONTAINER_APP_NAME"):
        return "azure-container-apps"
    if os.getenv("K_SERVICE"):
        return "google-cloud-run"
    return "local"


def app_name() -> str | None:
    """Nombre del servicio en Azure Container Apps o Cloud Run."""
    return os.getenv("CONTAINER_APP_NAME") or os.getenv("K_SERVICE")


def revision() -> str | None:
    """Obtiene la revisión de ACA; conserva K_REVISION para Cloud Run."""
    return os.getenv("CONTAINER_APP_REVISION") or os.getenv("K_REVISION")


def log_to_stdout() -> bool:
    return os.getenv("LOG_TO_STDOUT", "0").strip().lower() in {"1", "true", "yes"}


def set_trace_header(x_cloud_trace: str | None, traceparent: str | None) -> None:
    """Acepta el encabezado heredado de Google o el estándar W3C traceparent."""
    trace = None
    if traceparent and traceparent.count("-") >= 3:
        trace = traceparent.split("-")[1]
    elif x_cloud_trace:
        trace = x_cloud_trace.split("/")[0].strip() or None
    _cloud_trace.set(trace)


def emit_structured(event: dict) -> None:
    """Emite solo metadatos JSON a stdout para Azure Monitor/Cloud Logging."""
    if not log_to_stdout():
        return

    tools = [
        tool.get("name")
        for tool in (event.get("tool_calls") or [])
        if isinstance(tool, dict) and isinstance(tool.get("name"), str)
    ]
    trace = _cloud_trace.get()
    entry = {
        "severity": "INFO",
        "message": f"agent_request trace_id={event.get('trace_id')}",
        "component": "agenticops-agent",
        "platform": platform(),
        "service": app_name() or os.getenv("DD_SERVICE", "agenticops-api"),
        "agent_trace_id": event.get("trace_id"),
        "trace_id": trace,
        "channel": event.get("channel"),
        "latency_ms": event.get("latency_ms"),
        "provider": event.get("provider"),
        "model": event.get("model"),
        "tools": tools,
        "sources": event.get("sources"),
        "config": event.get("config"),
        "usage": event.get("usage"),
        "revision": revision(),
        "app_version": app_version(),
    }

    # Metadatos propios de Azure Container Apps, disponibles en tiempo de ejecución.
    for env_name, field_name in (
        ("CONTAINER_APP_NAME", "container_app_name"),
        ("CONTAINER_APP_HOSTNAME", "container_app_hostname"),
        ("CONTAINER_APP_REPLICA_NAME", "container_app_replica"),
    ):
        value = os.getenv(env_name)
        if value:
            entry[field_name] = value

    # Mantiene la correlación nativa de Cloud Logging para despliegues GCP antiguos.
    project = os.getenv("GOOGLE_CLOUD_PROJECT")
    if project and trace:
        entry["logging.googleapis.com/trace"] = f"projects/{project}/traces/{trace}"

    print(json.dumps(entry, ensure_ascii=False), file=sys.stdout, flush=True)
